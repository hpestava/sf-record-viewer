import os

from dotenv import load_dotenv

load_dotenv()

SF_LOGIN_URL = os.environ["SF_LOGIN_URL"]
SF_CLIENT_ID = os.environ["SF_CLIENT_ID"]
SF_CLIENT_SECRET = os.environ["SF_CLIENT_SECRET"]
SF_REDIRECT_URI = os.environ["SF_REDIRECT_URI"]
SESSION_SECRET = os.environ["SESSION_SECRET"]
SF_LIGHTNING_OUT_APP_ID = os.environ["SF_LIGHTNING_OUT_APP_ID"]

SESSION_HTTPS_ONLY = SF_REDIRECT_URI.startswith("https://")
