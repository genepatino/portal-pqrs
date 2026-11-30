from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, management, tickets

app = FastAPI(title="Portal PQRS API")

app.add_middleware(
    CORSMiddleware,
    # CORS_ORIGINS is a comma-separated string, e.g. "http://localhost:5173,https://..."
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(tickets.router)
app.include_router(management.router)


@app.get("/health")
def health():
    return {"status": "ok"}
