import json
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from simple_salesforce import Salesforce
from simple_salesforce.exceptions import (
    SalesforceError,
    SalesforceExpiredSession,
    SalesforceResourceNotFound,
)
from starlette.middleware.sessions import SessionMiddleware

from app import auth, config, salesforce

APP_DIR = Path(__file__).parent
VIEWER_BASE_HEIGHT = 150
VIEWER_ROW_HEIGHT = 33

app = FastAPI(title="SF Record Viewer")
app.add_middleware(SessionMiddleware, secret_key=config.SESSION_SECRET)
app.include_router(auth.router)
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")

templates = Jinja2Templates(directory=APP_DIR / "templates")


class LoginRequired(Exception):
    pass


@app.exception_handler(LoginRequired)
@app.exception_handler(SalesforceExpiredSession)
def handle_login_required(request: Request, error: Exception) -> Response:
    request.session.clear()
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail": "Not logged in"}, status_code=401)
    return RedirectResponse("/auth/login", status_code=303)


@app.exception_handler(SalesforceResourceNotFound)
def handle_not_found(request: Request, error: SalesforceResourceNotFound) -> Response:
    return JSONResponse({"detail": "Object not found"}, status_code=404)


@app.exception_handler(SalesforceError)
def handle_salesforce_error(request: Request, error: SalesforceError) -> Response:
    return JSONResponse({"detail": salesforce.error_message(error)}, status_code=400)


def require_client(request: Request) -> Salesforce:
    client = salesforce.get_client(request)
    if client is None:
        raise LoginRequired
    return client


def require_sobject_name(sobject_name: str) -> None:
    if not salesforce.is_valid_name(sobject_name):
        raise HTTPException(status_code=404, detail="Object not found")


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> Response:
    return templates.TemplateResponse(request, "home.html", {"user": request.session.get("user")})


@app.get("/objects", response_class=HTMLResponse)
def objects(request: Request, q: str = "", scope: str = "main") -> Response:
    client = require_client(request)
    sobjects = salesforce.list_sobjects(client)
    main = salesforce.main_sobjects(sobjects)
    in_scope = sobjects if scope == "all" else main
    return templates.TemplateResponse(
        request,
        "objects.html",
        {
            "sobjects": salesforce.search_sobjects(in_scope, q),
            "scope": scope,
            "main_total": len(main),
            "all_total": len(sobjects),
            "q": q,
            "user": request.session["user"],
        },
    )


@app.get("/objects/{sobject_name}", response_class=HTMLResponse)
def records(request: Request, sobject_name: str, page: int = 1) -> Response:
    client = require_client(request)
    require_sobject_name(sobject_name)

    context = {
        "sobject_name": sobject_name,
        "label": sobject_name,
        "error": None,
        "user": request.session["user"],
    }
    try:
        data = salesforce.get_records(client, sobject_name, page)
        context.update(
            label=data["label"],
            records_json=json.dumps(data),
            row_count=len(data["rows"]),
            page=data["page"],
            page_count=data["page_count"],
            frontdoor_url=salesforce.get_frontdoor_url(request),
            script_url=salesforce.lightning_out_script_url(request),
            app_id=config.SF_LIGHTNING_OUT_APP_ID,
            viewer_base_height=VIEWER_BASE_HEIGHT,
            viewer_row_height=VIEWER_ROW_HEIGHT,
        )
    except (SalesforceExpiredSession, SalesforceResourceNotFound):
        raise
    except SalesforceError as error:
        context["error"] = salesforce.error_message(error)
    except httpx.HTTPStatusError as error:
        context["error"] = error.response.text
    return templates.TemplateResponse(request, "records.html", context)


@app.get("/api/objects/{sobject_name}/records")
def records_page(request: Request, sobject_name: str, page: int = 1) -> dict:
    client = require_client(request)
    require_sobject_name(sobject_name)
    return salesforce.get_records(client, sobject_name, page)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
