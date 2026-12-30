from supabase import create_client, Client

from src.settings import get_setting

supabase: Client = create_client(
    get_setting("SUPABASE_URL", required=True),
    get_setting("SUPABASE_KEY", required=True)
)
