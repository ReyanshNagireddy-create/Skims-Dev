"""Supabase client factory (server-side, uses service role key)."""
from functools import lru_cache
from supabase import create_client, Client
from skim_api.config import get_settings


@lru_cache
def get_supabase() -> Client:
    s = get_settings()
    return create_client(s.supabase_url, s.supabase_service_role_key)
