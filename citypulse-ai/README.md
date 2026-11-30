# CityPulse AI Service

A standalone FastAPI microservice (ADR-005: AI runs independently of the
Node backend). If this service is offline, core CityPulse reporting and
tracking keep working (Principle 6, AI enhances, never blocks).

## What it does

One endpoint, `POST /api/v1/ai/chat`, backed by a LangChain agent that
picks the right tool per question:

| Question type | Tool used | How |
|---|---|---|
| "How long until a pothole gets fixed?" | `search_municipal_policy` | RAG over `data/policies/*.md` (FAISS + local sentence-transformer embeddings) |
| "What's the status of issue 671f...?" | `get_issue_by_id` | Calls your existing Node backend's `GET /issues/:id` |
| "How many issues are still reported?" | `get_issue_statistics` | Calls `GET /issues`, aggregates counts in Python |

No changes were made to the Node backend to support this -- the AI
service only ever calls its existing public API, using the same JWT the
citizen/officer/admin is already logged in with (forwarded via the
`Authorization` header), so the assistant never sees more than that user
is allowed to.

## Setup

```bash
cd citypulse-ai
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp env.example .env    # add your GROQ_API_KEY
uvicorn main:app --reload --port 8000
```

The chat model uses Groq and reads `GROQ_API_KEY` and `GROQ_MODEL` from
`.env`. The request's `Authorization` token is only forwarded to the CityPulse
backend tools; it is not an LLM API key.

Your Node backend (`citypulse-backend`) should already be running on the
port set in `BACKEND_BASE_URL` (defaults to `http://localhost:5000/api/v1`).

## Try it

```bash
curl -X POST http://localhost:8000/api/v1/ai/chat \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <a real JWT from /auth/login>" \
  -d '{"message": "What are the quiet hours for noise complaints?"}'
```

That question should route to `search_municipal_policy`. Try "how many
issues are currently in progress?" to see it route to
`get_issue_statistics` instead.

## Why it's structured this way (in case an interviewer asks)

- **Flat files, not layered like the Node backend.** This is a small,
  single-purpose service -- applying the full controller/service/repository
  treatment here would be over-engineering for what it does. The Node
  backend earns that structure because it's the core domain; this doesn't.
- **Tools call the REST API, not MongoDB directly.** Keeps the module
  boundary real: the AI service could be swapped, scaled, or torn down
  without touching data-access code anywhere else (ADR-005).
- **Retriever built once at startup, agent built per request.** The FAISS
  index is expensive to build and doesn't change per request; the agent's
  tools need the caller's JWT baked in, so those are cheap to rebuild
  each time rather than caching per-user agents.
