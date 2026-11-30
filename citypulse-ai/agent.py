"""
Builds the tool-calling agent. The LLM itself decides, per question,
whether it needs to search policy docs (RAG), call the backend for a
specific issue, call the backend for stats, or just answer directly.

Groq is used for the LLM: it hosts open models on custom inference
hardware built for low-latency serving, so responses come back noticeably
faster than typical hosted LLM APIs -- and it has a free tier, which
matters for a project meant to be run and demoed repeatedly without a
billing concern. Model availability on Groq's free/developer tier shifts
over time (e.g. the Llama 3.x models moved to Enterprise-only access) --
check https://console.groq.com/docs/models if GROQ_MODEL ever 404s.
"""

import os

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq

from tools import build_backend_tools, build_policy_tool

SYSTEM_PROMPT = """You are the CityPulse civic assistant, helping citizens, \
officers, and administrators of a municipal issue-tracking platform.

- For questions about rules, timelines, or procedures (e.g. "how long until \
a pothole gets fixed?"), use search_municipal_policy.
- For questions about a specific reported issue, use get_issue_by_id.
- For questions about counts or operational statistics (e.g. "how many \
issues are open right now?"), use get_issue_statistics.
- If a question needs no tool, answer directly and concisely.
- Never invent policy details or issue data that a tool did not return.
"""


def build_agent_executor(retriever, token: str) -> AgentExecutor:
    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
        temperature=0,
    )

    tools = [build_policy_tool(retriever), *build_backend_tools(token)]

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=False)
