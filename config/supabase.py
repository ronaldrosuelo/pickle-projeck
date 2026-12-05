"""Supabase client configuration"""
from supabase import create_client, Client
import os
from pathlib import Path
from dotenv import load_dotenv

# Always load from project root regardless of where script is called from
_root = Path(__file__).resolve().parent.parent
load_dotenv(_root / ".env")

supabase_url = os.getenv("SUPABASE_URL")
supabase_anon_key = os.getenv("SUPABASE_ANON_KEY")
supabase_service_key = os.getenv("SUPABASE_SERVICE_KEY")

# Client for regular operations (uses anon key with RLS)
supabase: Client = create_client(supabase_url, supabase_anon_key)

# Admin client for privileged operations (bypasses RLS)
supabase_admin: Client = create_client(supabase_url, supabase_service_key)
