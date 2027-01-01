
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

GAMES_FILE = BASE_DIR / "games.json"
HISTORY_FILE = BASE_DIR / "lowest_prices.json"

COUNTRY = "IN"
CURRENCY = "INR"

REQUEST_TIMEOUT = 30

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "465"))

EMAIL_USERNAME = os.getenv("EMAIL_USERNAME")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_TO = os.getenv("EMAIL_TO")

# EGData API
# Obtain an API key from https://devs.egdata.app/
EGDATA_API_KEY = os.getenv("EGDATA_API_KEY")

EGDATA_API_URL = (
    "https://devs.egdata.app/proxy/v1"
)

# Steam
STEAM_API_URL = (
    "https://store.steampowered.com/api/appdetails"
)
