"""
Tools the agent can call. Two categories:

1. search_municipal_policy - RAG over the curated policy docs (rag.py)
2. get_issue_by_id / get_issue_statistics - call the EXISTING Node backend's
   REST API. This is deliberate: the AI service never talks to MongoDB
   directly, keeping the module boundary clean (ADR-005) and meaning zero
   changes were needed on the Node side to add this assistant.

Tools that hit the backend need the caller's JWT, so they're built per
request via build_backend_tools(token) rather than as bare module-level
functions.
"""

import os
from collections import Counter

import httpx
from langchain_core.tools import tool

BACKEND_BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:5000/api/v1")


def build_policy_tool(retriever):
    @tool
    def search_municipal_policy(query: str) -> str:
        """Search curated municipal policy documents (pothole repair,
        noise ordinance, waste collection, drainage) to answer citizen
        questions about rules, timelines, or procedures. Use this for any
        question about POLICY or PROCESS, not for specific issue reports."""
        docs = retriever.invoke(query)
        if not docs:
            return "No relevant policy documents found."
        return "\n\n---\n\n".join(d.page_content for d in docs)

    return search_municipal_policy


def build_backend_tools(token: str):
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    @tool
    def get_issue_by_id(issue_id: str) -> str:
        """Look up a single reported civic issue by its MongoDB ObjectId
        and return its title, status, category, and department. Use this
        when the user asks about a SPECIFIC issue by ID."""
        try:
            resp = httpx.get(
                f"{BACKEND_BASE_URL}/issues/{issue_id}", headers=headers, timeout=10
            )
        except httpx.RequestError as exc:
            return f"Could not reach the backend: {exc}"

        if resp.status_code == 404:
            return f"No issue found with id {issue_id}."
        if resp.status_code == 401:
            return "Not authorized to view this issue -- please log in again."
        if resp.status_code != 200:
            return f"Backend returned an unexpected error ({resp.status_code})."

        issue = resp.json()["data"]["issue"]
        return (
            f"Title: {issue['title']}\n"
            f"Status: {issue['status']}\n"
            f"Category: {issue['category']}\n"
            f"Department: {(issue.get('department') or {}).get('name', 'Unassigned')}\n"
            f"Votes: {issue.get('voteCount', 0)}\n"
            f"Reported: {issue['createdAt']}"
        )

    @tool
    def get_issue_statistics(group_by: str = "status") -> str:
        """Return operational counts of civic issues grouped by 'status'
        or 'category'. Use this for questions like 'how many issues are
        still open' or 'what's the most reported issue category'."""
        if group_by not in ("status", "category"):
            group_by = "status"

        try:
            # Simple MVP approach: pull a large page and aggregate in
            # Python, rather than adding a new backend analytics endpoint.
            resp = httpx.get(
                f"{BACKEND_BASE_URL}/issues",
                params={"limit": 200},
                headers=headers,
                timeout=10,
            )
        except httpx.RequestError as exc:
            return f"Could not reach the backend: {exc}"

        if resp.status_code != 200:
            return f"Backend returned an unexpected error ({resp.status_code})."

        body = resp.json()
        issues = body["data"]["issues"]
        total = body.get("meta", {}).get("total", len(issues))

        counts = Counter(issue[group_by] for issue in issues)
        breakdown = "\n".join(f"- {key}: {count}" for key, count in counts.most_common())

        note = (
            f"\n\n(Based on the {len(issues)} most recent of {total} total issues.)"
            if total > len(issues)
            else ""
        )
        return f"Issue counts by {group_by}:\n{breakdown}{note}"

    return [get_issue_by_id, get_issue_statistics]
