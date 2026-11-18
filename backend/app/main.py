from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import auth, gestion, solicitudes

app = FastAPI(title="Portal PQRS API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origen.strip() for origen in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(solicitudes.router)
app.include_router(gestion.router)


@app.get("/health")
def health():
    return {"status": "ok"}
