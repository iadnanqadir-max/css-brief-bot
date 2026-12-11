"""All settings come from environment variables (set them on your hosting dashboard)."""
import json
import os

# --- Claude (Anthropic API) ---
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-haiku-5-5")  # cheaper; set to claude-sonnet-5-5 for richer briefs
MAX_SEARCHES = int(os.environ.get("MAX_SEARCHES", "8"))
WEB_SEARCH_TOOL = os.environ.get("WEB_SEARCH_TOOL", "web_search_20250305")

# --- WhatsApp Cloud API (Meta) ---
WA_TOKEN = os.environ.get("WA_TOKEN", "")                  # permanent system-user token
WA_PHONE_NUMBER_ID = os.environ.get("WA_PHONE_NUMBER_ID", "1487333304469981")
WA_VERIFY_TOKEN = os.environ.get("WA_VERIFY_TOKEN", "change-me")  # any secret word you choose
OWNER_WHATSAPP = os.environ.get("OWNER_WHATSAPP", "")      # your number, e.g. 923001234567 (no +)
WA_TEMPLATE_NAME = os.environ.get("WA_TEMPLATE_NAME", "daily_brief_ready")
WA_TEMPLATE_LANG = os.environ.get("WA_TEMPLATE_LANG", "en")

# --- Instagram Graph API ---
# Instagram accounts to post to. "auto": True = posts at 7:45 unless you reply SKIP;
# "auto": False = only posts after you reply OK on WhatsApp.
IG_ACCOUNTS = json.loads(os.environ.get("IG_ACCOUNTS", json.dumps([
    {"name": "irizmemon", "id": "17841405449795630", "page_id": "107341878322457", "auto": True},
    # To add @cssvission later: {"name": "cssvission", "id": "17841453720247640", "page_id": "101173642710099", "auto": True},
])))
IG_TOKEN = os.environ.get("IG_TOKEN", "")          # optional: a Page token that never expires
IG_USER_TOKEN = os.environ.get("IG_USER_TOKEN", "")  # your long-lived user token (from Access Token Debugger)
GRAPH_VERSION = os.environ.get("GRAPH_VERSION", "v27.0")
WA_BUSINESS_ACCOUNT_ID = os.environ.get("WA_BUSINESS_ACCOUNT_ID", "1803627560935292")

# --- App ---
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")  # e.g. https://css-brief.onrender.com
RUN_SECRET = os.environ.get("RUN_SECRET", "change-me-too")  # protects the /run endpoint
DATA_DIR = os.environ.get("DATA_DIR", "data")

# --- Branding ---
BRAND_HANDLE = os.environ.get("BRAND_HANDLE", "@irizmemon")
BRAND_NAME = os.environ.get("BRAND_NAME", "Daily Current Affairs")
PAPERS = os.environ.get("PAPERS", "Dawn, The Nation, The Washington Post, The New York Times, Newsweek, Middle East Eye, Middle East Monitor, Reuters, BBC, Al Jazeera, The Economist, Foreign Policy")
