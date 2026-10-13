from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from app import auth, config

app = FastAPI(title="SF Record Viewer")
app.add_middleware(SessionMiddleware, secret_key=config.SESSION_SECRET)
app.include_router(auth.router)

templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "home.html", {"user": request.session.get("user")})


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
