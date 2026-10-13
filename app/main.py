from fastapi import FastAPI

app = FastAPI(title="SF Record Viewer")


@app.get("/")
def home() -> dict[str, str]:
    return {"message": "SF Record Viewer is running"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
