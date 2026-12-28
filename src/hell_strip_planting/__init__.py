import uvicorn


def main() -> None:
    """Run the local application server."""
    uvicorn.run(
        "hell_strip_planting.health:app",
        host="127.0.0.1",
        port=8000,
        access_log=False,
    )
