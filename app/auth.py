import base64
import hashlib
import secrets
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from app import config

router = APIRouter(prefix="/auth")

SCOPES = "api refresh_token openid"


def make_code_challenge(code_verifier: str) -> str:
    digest = hashlib.sha256(code_verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


@router.get("/login")
def login(request: Request) -> RedirectResponse:
    state = secrets.token_urlsafe(32)
    code_verifier = secrets.token_urlsafe(64)
    request.session["oauth_state"] = state
    request.session["code_verifier"] = code_verifier

    params = {
        "response_type": "code",
        "client_id": config.SF_CLIENT_ID,
        "redirect_uri": config.SF_REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
        "code_challenge": make_code_challenge(code_verifier),
        "code_challenge_method": "S256",
    }
    return RedirectResponse(f"{config.SF_LOGIN_URL}/services/oauth2/authorize?{urlencode(params)}")
