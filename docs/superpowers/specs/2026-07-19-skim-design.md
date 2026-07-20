# Skim — Design Spec

**Date:** 2026-07-19
**Status:** Approved for planning
**Owner:** Reyansh (solo)

---

## 1. Product

**Skim** is a document-Q&A web app. A user uploads any long document (PDF, DOCX, PPTX, TXT/MD, or a URL) and asks a natural-language question. Skim returns a detailed, cited answer in a split-view: the source document renders on the left, the AI answer streams on the right, and every claim in the answer is a clickable citation that jumps the viewer to the exact page and highlights the passage.

**One-line pitch:** *"The AI reader for docs too long to read."*

**Target users:** students, analysts, lawyers, ops staff, and researchers who are handed 200+ page material and told to find or synthesize specific information.

**Primary competitor benchmark:** NotebookLM, ChatPDF, Adobe AI Assistant. Skim's differentiators:
- Split-view with pixel-accurate clickable citations (the "wow" moment).
- Universal ingest (not just PDFs).
- Handles scanned pages via automatic vision fallback without user having to think about it.
- Premium, hand-crafted UI (see feedback_design_quality).

---

## 2. Goals & Non-Goals

### Goals (v1)
- Ship a shippable MVP in ~10–14 days of solo build time.
- Support PDF, DOCX, PPTX, TXT/MD, and URL ingest.
- Handle both digital and scanned/image PDFs via an automatic fast-then-vision pipeline.
- Retrieve with high precision (hybrid vector + BM25, then reranked) so answers cite the *right* passages.
- Render answers with clickable page citations that scroll the viewer and highlight the source passage.
- Ship anonymous ephemeral use + optional Supabase login for a persistent library.
- Look and feel like a premium, hand-crafted product — not generic AI slop.

### Non-Goals (v1)
- Multi-doc chat UI (schema supports it; feature ships v1.1).
- Team/shared workspaces.
- Live Stripe billing (stubbed only; app launches fully free).
- iOS/Android app (planned; reuses backend).
- Highlights, annotations, note-taking, export.
- Public shareable answer links.
- Anything requiring a fine-tuned model.

---

## 3. Architecture

Three services, one primary datastore.

```
┌─────────────────┐         ┌──────────────────┐         ┌─────────────────┐
│  Next.js 15     │ ──API──▶│  FastAPI (Python)│ ──────▶ │  Anthropic API  │
│  App Router     │         │  Ingest + RAG    │         │  Claude Sonnet  │
│  Vercel         │         │  Modal           │         │  4.6            │
└────────┬────────┘         └────────┬─────────┘         └─────────────────┘
         │                           │                    ┌─────────────────┐
         │                           ├───────────────────▶│  Voyage AI      │
         │                           │                    │  voyage-3 +     │
         │                           │                    │  rerank-2       │
         │                           │                    └─────────────────┘
         │                           ▼
         │                  ┌──────────────────┐          ┌─────────────────┐
         └─────────────────▶│  Supabase        │          │  Upstash Redis  │
                            │  Postgres +      │          │  Rate limits    │
                            │  pgvector +      │          └─────────────────┘
                            │  Auth + Storage  │
                            └──────────────────┘
```

**Justifications:**
- **Next.js on Vercel** — best React DX, edge-cached marketing pages, streamed responses easy.
- **FastAPI on Modal** — LlamaIndex / PyMuPDF / marker / zerox are all Python; Modal scales to zero when idle.
- **Supabase** — 1 dependency covering Postgres, pgvector, auth, and file storage cuts infra sprawl for a solo builder.
- **Voyage AI** — best-in-class open embedding + rerank models, cheap, work well paired with Claude answers.
- **Upstash Redis** — serverless Redis for rate limits without running a Redis instance.

### API surface (two endpoints)

- `POST /ingest` — accepts a file upload or URL, streams progress via SSE, returns `document_id` when ready.
- `POST /query` — accepts `{document_id, question, chat_history}`, streams the Claude answer with inline citation markers, plus a trailing JSON blob mapping each marker to `{page, snippet, bbox}`.

---

## 4. Ingest Pipeline

Server-side chain for every uploaded source:

1. **Detect source type** — PDF / DOCX / PPTX / HTML / TXT / MD / image.
2. **Extract text (fast path)**
   - PDF → PyMuPDF
   - DOCX → python-docx
   - PPTX → python-pptx
   - URL → trafilatura + readability-lxml
   - Image → Tesseract fallback
3. **Auto vision fallback** — for PDFs, any page returning <30 chars from PyMuPDF is re-processed via `marker` (best structure recovery) with `zerox` as a fallback for pages where marker fails. Only pages that need vision pay the vision cost.
4. **Chunk** — LlamaIndex `SemanticSplitterNodeParser`, target ~512 tokens, 15% overlap. Every chunk retains `{document_id, page_number, char_offset_start, char_offset_end, source_file}`.
5. **Embed** — Voyage `voyage-3` (1024-dim), batched.
6. **Store** — insert chunks and embeddings into Postgres (`chunks` table with `vector(1024)` column, HNSW index `(m=16, ef_construction=64)`).
7. **Return** `document_id`, page count, thumbnail (first-page PNG), title (from metadata or filename).

**Progress streaming:** SSE events at each stage (`parsing`, `chunking`, `embedding`, `ready`) so the frontend can show a real progress bar — critical for premium feel on large uploads.

### Data model (Postgres)

```
users          (id, email, created_at, plan)              -- plan default 'pro'
sessions       (id, user_id nullable, ip_hash, created_at, expires_at)
documents      (id, owner_id nullable, session_id, title, page_count,
                source_type, storage_key, thumbnail_key, status,
                created_at, expires_at)                    -- expires_at set for anon
chunks         (id, document_id, page_number, text,
                embedding vector(1024), char_offsets int4range)
chats          (id, owner_id nullable, document_id, session_id, created_at)
messages       (id, chat_id, role, content, citations jsonb, created_at)
usage_events   (id, actor_id, kind, cost_estimate, created_at)  -- for observability
```

Row-level security in Supabase enforces `owner_id = auth.uid()` on all user-owned tables. Anonymous rows are scoped by `session_id` and auto-purged by a scheduled Postgres function every hour.

---

## 5. Retrieval & Answer Pipeline

Per user question:

1. **Embed the question** — Voyage `voyage-3`.
2. **Hybrid retrieve**
   - Top-20 chunks by cosine similarity via pgvector.
   - Top-20 chunks by Postgres full-text (`ts_rank_cd`) BM25-style match.
   - Union, dedupe by `chunk_id`.
3. **Rerank** — Voyage `rerank-2` over the union, keep top 8.
4. **Refusal short-circuit** — if reranker top score < 0.5, return *"I couldn't find that in this document."* without calling Claude. Prevents hallucination.
5. **Prompt assembly**
   - System prompt fixes tone (detailed but concise), forbids external knowledge, requires citations.
   - Each retained chunk is injected as `[^c{chunk_id} | p.{page}] {text}`.
   - Followed by chat history (last 6 turns) + the current question.
6. **Generate** — Claude Sonnet 4.6, streamed to the client.
7. **Citation post-processing** — on stream close, the server maps every `[^c123]` marker in the answer to `{chunk_id, page_number, snippet, bbox}` and appends this JSON to the SSE stream. Frontend renders markers as clickable pills.

---

## 6. Auth, Storage, Rate Limits

### Auth (Supabase)
- Magic-link email.
- Google OAuth.
- (Apple deferred to iOS app.)
- Anonymous users: no auth; a `session_id` cookie ties them to their ephemeral docs.

### Storage
- Supabase Storage private bucket `documents/`.
- Access via short-lived signed URLs; the PDF viewer fetches directly from Supabase.

### Rate limits (Upstash Redis, sliding window)
- Anonymous (per IP): 3 documents / 20 questions per 24h.
- Logged-in: 25 documents / 200 questions per day.
- Hard file caps: 2,000 pages, 50 MB.

### Billing
- Stripe integration is scaffolded but not wired live.
- `users.plan` field defaults to `'pro'` for everyone in v1.
- Flipping monetization on later is a config change (enable Stripe webhook, gate features on `plan`), not a rewrite.

---

## 7. Frontend UX

### Screens (v1)

1. **Landing** — hero, giant drop-zone ("Drop a PDF, ask anything"), three example documents playable in one click. No signup wall.
2. **Doc workspace** *(the star)* — split view:
   - Left 55%: `react-pdf` viewer with thumbnails, zoom, page highlight on citation click.
   - Right 45%: chat thread. AI messages render inline citation chips (e.g., `[p. 137]`). Clicking a chip scrolls the left viewer to page 137 and pulses a highlight on the exact source passage (using `bbox` from citation JSON).
   - Header: doc title, page count, "add another doc" button (schema supports; UI disabled until v1.1).
3. **Library** *(logged-in only)* — grid of doc thumbnails; sort by last-opened; search across all your chat history.
4. **Auth modal** — appears only when a user tries to save/persist a chat. Never a hard wall.

### Design system
- Tailwind + shadcn/ui as skeleton, then heavily customized. Not stock shadcn.
- Typography: Inter (UI), one serif (Newsreader) for AI answer body — signals "reading tool," not "chatbot."
- Palette: near-white background, deep ink text, one accent (candidates: warm amber, muted electric blue — mocked and picked in frontend-design phase).
- Motion: minimal, purposeful — citation highlight pulse, streaming token cursor, easing on page-turn scroll.

---

## 8. Deployment

- **Web:** Vercel (production + preview per branch).
- **Python service:** Modal (scale-to-zero). Fly.io fallback if Modal has issues on specific parsing workloads.
- **Database / auth / storage:** Supabase (free tier initially).
- **Redis:** Upstash (free tier).
- **Secrets:** Vercel env vars mirrored to Modal via `modal secret`.
- **Observability:** Vercel Analytics + Supabase logs + custom `usage_events` table for cost tracking.

---

## 9. Path to iOS

- Expo/RN app (same stack as Lumora) hits the identical FastAPI backend — 100% reuse.
- PDF rendering via `react-native-pdf`.
- Auth: Sign in with Apple + Supabase (Apple required for App Store).
- Ships **after** web MVP has validated product-market fit and monetization.

---

## 10. MVP Scope Summary

**In v1:**
- Ingest: PDF, DOCX, PPTX, URL, TXT/MD
- Auto text → vision fallback for scanned PDF pages
- Hybrid retrieve + rerank + refusal short-circuit
- Split-view doc workspace with clickable citations
- Anonymous ephemeral + Supabase login for persistent library
- Rate limits, file-size and page-count caps
- Streaming SSE for both ingest progress and answer generation

**Deferred:**
- Multi-doc chat UI (schema supports; ships v1.1)
- Stripe activation
- iOS app
- Team workspaces, sharing, exports, annotations, highlights

---

## 11. Open Items

- **Domain not chosen** — candidates: `skim.app`, `getskim.com`, `useskim.com`. Remind user before launch.
- **Accent color** — warm amber vs muted electric blue; decided during frontend-design phase.
- **Modal vs Fly.io** — start on Modal; revisit if parsing throughput is inconsistent.

---

## 12. Rough Cost Model (per 1,000 monthly free users, back-of-envelope)

Assumptions: avg user uploads 2 docs, asks 6 questions, avg doc 40 pages (~30k tokens), 90% digital / 10% scanned.

- Embeddings (Voyage): ~$5
- Rerank (Voyage): ~$1
- Claude Sonnet 4.6 answers (~2k out per Q): ~$60
- Vision fallback (marker + Claude vision, 10% of pages): ~$25
- Supabase / Vercel / Modal / Upstash free tiers: $0

**~$90/mo per 1,000 free users.** Manageable at the pace of a small launch; rate limits are the safety valve. Monetization flip covers this many times over.
