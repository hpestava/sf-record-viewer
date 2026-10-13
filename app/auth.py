import base64
import hashlib
import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app import config, token_store

router = APIRouter(prefix="/auth")

SCOPES = "api web openid"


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


@router.get("/callback")
def callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    error_description: str | None = None,
) -> RedirectResponse:
    if error:
        raise HTTPException(status_code=400, detail=error_description or error)

    expected_state = request.session.pop("oauth_state", None)
    code_verifier = request.session.pop("code_verifier", None)
    if not code or not state or not expected_state or not secrets.compare_digest(state, expected_state):
        raise HTTPException(status_code=400, detail="Invalid OAuth state")

    token_response = httpx.post(
        f"{config.SF_LOGIN_URL}/services/oauth2/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "client_id": config.SF_CLIENT_ID,
            "client_secret": config.SF_CLIENT_SECRET,
            "redirect_uri": config.SF_REDIRECT_URI,
            "code_verifier": code_verifier,
        },
    )
    tokens = token_response.json()
    if token_response.status_code != 200:
        raise HTTPException(status_code=400, detail=tokens.get("error_description", "Token exchange failed"))

    userinfo_response = httpx.get(
        f"{tokens['instance_url']}/services/oauth2/userinfo",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    userinfo_response.raise_for_status()
    userinfo = userinfo_response.json()

    request.session["session_id"] = token_store.save(tokens["access_token"], tokens["instance_url"])
    request.session["user"] = {"name": userinfo["name"], "username": userinfo["preferred_username"]}
    return RedirectResponse("/", status_code=303)


def sign_out(request: Request) -> None:
    token_store.delete(request.session.get("session_id"))
    request.session.clear()


@router.get("/logout")
def logout(request: Request) -> RedirectResponse:
    sign_out(request)
    return RedirectResponse("/", status_code=303)
