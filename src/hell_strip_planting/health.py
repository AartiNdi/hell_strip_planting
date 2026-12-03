from fastapi import FastAPI

app = FastAPI(title="Hell Strip Identifier")


@app.get("/health")
def get_health() -> dict[str, str]:
    """Return the stable application health response."""
    return {"status": "ok"}
