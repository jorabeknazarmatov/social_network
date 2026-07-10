from fastapi import FastAPI

from app.api.router import api_router

app = FastAPI(
    title="Mini Social Network API",
    version="0.1.0",
    description="Backend for a mini social network (test assignment).",
)

app.include_router(api_router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
