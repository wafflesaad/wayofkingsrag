from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src import config
from src.db import init_db
from src.routers import auth, query


app = FastAPI(title="Way of Kings RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.FRONTEND_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(query.router)
