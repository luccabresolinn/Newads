"""
Configuration module for the anuncios project.

Loads environment variables and defines all project constants.
Validates required environment variables at import time.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# === REQUIRED ENVIRONMENT VARIABLES ===
FACEBOOK_ACCESS_TOKEN = os.getenv("FACEBOOK_ACCESS_TOKEN", "").strip()
FACEBOOK_APP_ID = os.getenv("FACEBOOK_APP_ID", "").strip()
FACEBOOK_APP_SECRET = os.getenv("FACEBOOK_APP_SECRET", "").strip()
APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN", "").strip()
SIMILARWEB_API_KEY = os.getenv("SIMILARWEB_API_KEY", "").strip()
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()

# === CONSTANTS ===
MAX_ADS_PER_RUN = int(os.getenv("MAX_ADS_PER_RUN", "5000"))
MIN_DAYS_RUNNING = int(os.getenv("MIN_DAYS_RUNNING", "20"))
TOP_ADVERTISERS_TO_ENRICH = int(os.getenv("TOP_ADVERTISERS_TO_ENRICH", "200"))
TARGET_COUNTRIES = os.getenv("TARGET_COUNTRIES", "BR").split(",")
BATCH_SIZE = 20
MAX_TELEGRAM_ALERTS = 5

# === API ENDPOINTS ===
BASE_URL = "https://graph.facebook.com/v19.0/ads_archive"
SIMILARWEB_API_URL = "https://api.similarweb.com/v1/website"
ANTHROPIC_MODEL = "claude-haiku-4-5"

# === HTTP CONFIGURATION ===
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
REQUEST_TIMEOUT = 10
REQUEST_MAX_RETRIES = 3

# === PROJECT PATHS ===
ROOT_DIR = Path(__file__).parent
LOGS_DIR = ROOT_DIR / "logs"
DATA_DIR = ROOT_DIR / "data"
DB_PATH = ROOT_DIR / "anuncios.db"
OUTPUTS_DIR = ROOT_DIR / "outputs"

# Create directories if they don't exist
LOGS_DIR.mkdir(exist_ok=True)
DATA_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)

# === EXCLUDED CATEGORIES AND DOMAINS ===
EXCLUDED_AD_CATEGORIES = [
    "HOUSING",
    "EMPLOYMENT",
    "CREDIT",
    "ISSUES_ELECTIONS_POLITICS",
    "ONLINE_GAMBLING_AND_GAMING"
]

EXCLUDED_DOMAINS = [
    "amazon.com",
    "amazon.com.br",
    "mercadolivre.com",
    "americanas.com",
    "shopee.com",
    "magalu.com",
    "ifood.com",
    "nubank.com",
    "facebook.com",
    "instagram.com",
    "google.com"
]

# === ENRICHMENT THRESHOLDS ===
TRAFFIC_INCREASE_THRESHOLD = 1.15  # 15% increase = uptrend
TRAFFIC_DECREASE_THRESHOLD = 0.85  # 15% decrease = downtrend

# === SCORING THRESHOLDS ===
CONFIDENCE_MINIMUM = 60  # Skip classification if confidence < 60
TIER_THRESHOLDS = {
    "S": (80, 100),
    "A": (65, 79),
    "B": (50, 64),
    "C": (35, 49),
    "D": (0, 34)
}

# === AFFILIATE PLATFORMS ===
AFFILIATE_PLATFORMS = ["hotmart", "monetizze", "eduzz"]
AFFILIATE_PATH_PATTERNS = [
    "/afiliados",
    "/affiliates",
    "/parceiros",
    "/programa-de-afiliados",
    "/affiliate-program"
]
MAX_AFFILIATE_PATHS_TO_CHECK = 2  # Limit to reduce HTTP calls and speed up processing

# === VALIDATION ===
def validate_config() -> None:
    """Validate that all required environment variables are set.
    
    Should be called at application entry points to ensure proper configuration.
    """
    required_vars = {
        "FACEBOOK_ACCESS_TOKEN": FACEBOOK_ACCESS_TOKEN,
        "ANTHROPIC_API_KEY": ANTHROPIC_API_KEY,
        "TELEGRAM_BOT_TOKEN": TELEGRAM_BOT_TOKEN,
        "TELEGRAM_CHAT_ID": TELEGRAM_CHAT_ID,
    }
    
    missing = [key for key, value in required_vars.items() if not value]
    
    if missing:
        raise EnvironmentError(
            f"Missing required environment variables: {', '.join(missing)}\n"
            f"See .env.example for required configuration."
        )


if __name__ == "__main__":
    validate_config()
    print("✓ Configuration loaded successfully")
