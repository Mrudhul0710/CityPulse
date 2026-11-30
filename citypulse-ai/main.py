"""
CityPulse AI Service -- a standalone FastAPI microservice (ADR-005).
Runs independently of the Node backend; if this service is down, core
CityPulse reporting and tracking still work (Principle 6: AI should
enhance, never block).
"""

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent import build_agent_executor
from rag import build_policy_retriever

load_dotenv()

# The retriever is expensive to build (embeds every policy doc), so it's
# built once at startup and reused across requests. The agent itself is
# rebuilt per request because it needs the caller's JWT baked into its
# backend-calling tools.
_state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    _state["retriever"] = build_policy_retriever()
    yield
    _state.clear()


app = FastAPI(title="CityPulse AI Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten to the frontend's origin in production
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    answer: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/v1/ai/chat", response_model=ChatResponse)
async def chat(body: ChatRequest, authorization: str | None = Header(default=None)):
    # Forward the citizen/officer/admin's own JWT through to the backend
    # tools, so the assistant only ever sees what that user is allowed to
    # see -- it doesn't have its own elevated service account.
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ")

    executor = build_agent_executor(_state["retriever"], token)
    result = await executor.ainvoke({"input": body.message})

    return ChatResponse(answer=result["output"])
