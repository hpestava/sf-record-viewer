import json
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from simple_salesforce.exceptions import (
    SalesforceError,
    SalesforceExpiredSession,
    SalesforceResourceNotFound,
)
from starlette.middleware.sessions import SessionMiddleware

from app import auth, config, salesforce

app = FastAPI(title="SF Record Viewer")
app.add_middleware(SessionMiddleware, secret_key=config.SESSION_SECRET)
app.include_router(auth.router)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "home.html", {"user": request.session.get("user")})


@app.get("/objects", response_class=HTMLResponse)
def objects(request: Request, q: str = "", scope: str = "main") -> Response:
    client = salesforce.get_client(request)
    if client is None:
        return RedirectResponse("/auth/login", status_code=303)
    try:
        sobjects = salesforce.list_sobjects(client)
    except SalesforceExpiredSession:
        request.session.clear()
        return RedirectResponse("/auth/login", status_code=303)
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
    client = salesforce.get_client(request)
    if client is None:
        return RedirectResponse("/auth/login", status_code=303)
    if not salesforce.is_valid_name(sobject_name):
        raise HTTPException(status_code=404, detail="Object not found")

    context = {
        "sobject_name": sobject_name,
        "label": sobject_name,
        "error": None,
        "user": request.session["user"],
    }
    try:
        data = salesforce.get_records(client, sobject_name, page)
        context["label"] = data["label"]
        context["records_json"] = json.dumps(data)
        context["row_count"] = len(data["rows"])
        context["page"] = data["page"]
        context["page_count"] = data["page_count"]
        context["frontdoor_url"] = salesforce.get_frontdoor_url(request)
        context["script_url"] = salesforce.lightning_out_script_url(request)
        context["app_id"] = config.SF_LIGHTNING_OUT_APP_ID
    except SalesforceExpiredSession:
        request.session.clear()
        return RedirectResponse("/auth/login", status_code=303)
    except SalesforceResourceNotFound:
        raise HTTPException(status_code=404, detail="Object not found")
    except SalesforceError as error:
        context["error"] = salesforce.error_message(error)
    except httpx.HTTPStatusError as error:
        context["error"] = error.response.text
    return templates.TemplateResponse(request, "records.html", context)


@app.get("/api/objects/{sobject_name}/records")
def records_page(request: Request, sobject_name: str, page: int = 1) -> dict:
    client = salesforce.get_client(request)
    if client is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    if not salesforce.is_valid_name(sobject_name):
        raise HTTPException(status_code=404, detail="Object not found")
    try:
        return salesforce.get_records(client, sobject_name, page)
    except SalesforceExpiredSession:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Session expired")
    except SalesforceResourceNotFound:
        raise HTTPException(status_code=404, detail="Object not found")
    except SalesforceError as error:
        raise HTTPException(status_code=400, detail=salesforce.error_message(error))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
