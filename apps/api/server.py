import os
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("api")

OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY", "")
FD_KEY = os.environ.get("FOOTBALL_DATA_ORG_TOKEN", "")
AS_KEY = os.environ.get("ALL_SPORTS_API_KEY", "")

app = FastAPI(
    title="Football Intelligence API",
    version="1.0.0",
    description="AI-powered football predictions using ensemble models",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    task_type: str = "fast_analysis"
    max_tokens: int = 400

@app.get("/")
async def root():
    return {"status": "healthy", "version": "1.0.0"}

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "ai_gateway": {
            "configured": bool(OPENROUTER_KEY),
            "total_candidates": 3,
        }
    }

@app.post("/ai/chat")
async def chat(request: ChatRequest):
    if not OPENROUTER_KEY:
        raise HTTPException(status_code=500, detail="OpenRouter API key not configured")
    
    from services.ai_router import AIRouter
    router = AIRouter(OPENROUTER_KEY)
    
    result = await router.complete(
        system_prompt="You are a concise football analysis assistant.",
        user_message=request.message,
        task_type=request.task_type,
        max_tokens=request.max_tokens,
    )
    
    return result

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
