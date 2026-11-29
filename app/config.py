import os

from dotenv import load_dotenv

load_dotenv()

COMPETITION = "PL" 
FORM_GAMES = 5 


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
    FOOTBALL_DATA_API_KEY = os.getenv("FOOTBALL_DATA_API_KEY", "")
    API_BASE = os.getenv("API_BASE", "https://api.football-data.org/v4")

    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 3600
    MATCHES_TTL = int(os.getenv("MATCHES_TTL", "300"))
    STANDINGS_TTL = int(os.getenv("STANDINGS_TTL", "300"))
