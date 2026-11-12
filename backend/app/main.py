from fastapi import FastAPI

from app.routers import auth, gestion, solicitudes

app = FastAPI(title="Portal PQRS API")

app.include_router(auth.router)
app.include_router(solicitudes.router)
app.include_router(gestion.router)


@app.get("/health")
def health():
    return {"status": "ok"}