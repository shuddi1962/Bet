import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("api")

API_KEY = os.environ.get("OPENROUTER_API_KEY", "")

app = FastAPI(title="Football Intelligence API", version="1.0.0", docs_url="/docs", redoc_url="/redoc")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"status": "healthy", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "ai_configured": bool(API_KEY),
    }
