import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (registra as tabelas)
from .database import Base, engine
from .routers import auth, calculator, reminders, supplements, workouts


@asynccontextmanager
async def lifespan(app: FastAPI):
    # MVP: cria as tabelas na subida. Para evoluir o schema em produção, migrar para Alembic.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Vortex API",
    description="Backend do MVP do Vortex: autenticação, treinos, suplementos, lembretes e calculadora.",
    version="0.1.0",
    lifespan=lifespan,
)

origins = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (auth, workouts, supplements, reminders, calculator):
    app.include_router(r.router)


@app.get("/health", tags=["infra"])
def health():
    return {"status": "ok"}
