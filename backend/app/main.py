
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.chat import router as chat_router
from app.services.database import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize application resources on startup."""
    initialize_database()
    yield


app = FastAPI(
    title="SupportFlow AI",
    description="An AI-powered customer support conversational assistant.",
    version="0.1.0",
    lifespan=lifespan,
)


allowed_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in allowed_origins.split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "message": "Welcome to SupportFlow AI",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "SupportFlow AI",
    }


app.include_router(chat_router)