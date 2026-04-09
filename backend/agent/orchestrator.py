"""LangGraph AI agent orchestrator — the brain of DarkLens."""

from typing import Any, AsyncGenerator, TypedDict

from langgraph.graph import END, START, StateGraph
import structlog

from backend.agent.prompts import SYSTEM_PROMPT, PLAN_PROMPT, ROUTE_PROMPT, ANALYZE_PROMPT
from backend.agent.tools import (
    crawl_url,
    get_threat_intel,
    search_indexed_data,
    summarize_content,
    translate_content,
)
from backend.config import settings

logger = structlog.get_logger()

_client = None


def _get_client():
    """Get the LLM client based on the configured provider."""
    global _client
    if _client is None:
        if settings.llm_provider == "ollama":
            from openai import AsyncOpenAI
            _client = AsyncOpenAI(
                base_url=f"{settings.ollama_base_url}/v1",
                api_key="ollama",
            )
        else:
            import anthropic
            _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


def _get_model() -> str:
    if settings.llm_provider == "ollama":
        return settings.ollama_model
    return settings.default_model


async def _llm_call(system: str, user_content: str, max_tokens: int = 256) -> str:
    """Unified LLM call that works with both providers."""
    client = _get_client()
    if settings.llm_provider == "ollama":
        response = await client.chat.completions.create(
            model=_get_model(),
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_content},
            ],
        )
        return response.choices[0].message.content.strip()
    else:
        response = await client.messages.create(
            model=_get_model(),
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user_content}],
        )
        return response.content[0].text.strip()


# ── Agent state ──────────────────────────────────────────────────────

class AgentState(TypedDict):
    query: str
    messages: list[dict[str, str]]
    plan: str
    route: str
    crawl_results: dict[str, Any]
    analysis: str
    response: str
    sources: list[dict[str, Any]]
    session_id: str


# ── Node functions ───────────────────────────────────────────────────

async def plan_node(state: AgentState) -> dict:
    """Decide the approach for the user's query."""
    prompt = PLAN_PROMPT.format(query=state["query"])
    plan = await _llm_call("You are a research planning assistant.", prompt, max_tokens=256)
    logger.info("plan_generated", plan=plan[:100])
    return {"plan": plan}


async def route_node(state: AgentState) -> dict:
    """Determine which action branch to take."""
    prompt = ROUTE_PROMPT.format(plan=state["plan"], query=state["query"])
    route = (await _llm_call("You are a routing assistant.", prompt, max_tokens=32)).lower()

    # Normalize to valid routes
    if "crawl" in route:
        route = "crawl"
    elif "search" in route:
        route = "search"
    elif "analyze" in route:
        route = "analyze"
    else:
        route = "respond"

    logger.info("route_selected", route=route)
    return {"route": route}


def route_decision(state: AgentState) -> str:
    """Conditional edge: route to the appropriate node."""
    route = state.get("route", "respond")
    if route == "crawl":
        return "crawl"
    elif route in ("search", "analyze"):
        return "analyze"
    return "respond"


async def crawl_node(state: AgentState) -> dict:
    """Execute a crawl based on the query."""
    # Extract URL from query if present
    import re

    url_match = re.search(r"https?://[^\s]+|[a-z2-7]{16,56}\.onion[^\s]*", state["query"])
    if url_match:
        url = url_match.group()
        if not url.startswith("http"):
            url = f"http://{url}"
        result = await crawl_url(url, depth=1)
        return {"crawl_results": result}
    else:
        return {"crawl_results": {"message": "No URL found in query. Use search instead.", "status": "skipped"}}


async def analyze_node(state: AgentState) -> dict:
    """Search and analyze indexed data for the query."""
    search_results = await search_indexed_data(state["query"])
    threat_intel = await get_threat_intel(state["query"])

    sources = []
    for result in search_results.get("results", [])[:8]:
        sources.append({
            "url": result.get("url", ""),
            "title": result.get("url", "").split("/")[-1] or "Document",
            "excerpt": result.get("excerpt", "")[:200],
            "score": result.get("score", 0),
            "threat_level": _severity_label(result.get("severity", 0)),
        })

    # Build analysis prompt
    data_summary = "\n".join(
        f"- [{r.get('threat_type', 'unknown')}] {r.get('url', '')}: {r.get('excerpt', '')[:200]}"
        for r in search_results.get("results", [])[:8]
    )

    analysis = await _llm_call(
        SYSTEM_PROMPT,
        ANALYZE_PROMPT.format(query=state["query"], data=data_summary),
        max_tokens=1024,
    )

    return {"analysis": analysis, "sources": sources}


async def respond_node(state: AgentState) -> dict:
    """Generate the final response — this is the streaming node."""
    # Build context from prior steps
    context_parts = []
    if state.get("plan"):
        context_parts.append(f"Approach: {state['plan']}")
    if state.get("crawl_results"):
        context_parts.append(f"Crawl results: {state['crawl_results']}")
    if state.get("analysis"):
        context_parts.append(f"Analysis:\n{state['analysis']}")

    context = "\n\n".join(context_parts)
    messages = list(state.get("messages", []))
    messages.append({
        "role": "user",
        "content": f"{state['query']}\n\n---\nInternal context (do not quote verbatim):\n{context}" if context else state["query"],
    })

    response_text = await _llm_call(
        SYSTEM_PROMPT,
        messages[-1]["content"],
        max_tokens=2048,
    )

    return {"response": response_text}


# ── Graph construction ───────────────────────────────────────────────

def build_graph() -> StateGraph:
    """Build and compile the LangGraph agent."""
    graph = StateGraph(AgentState)

    graph.add_node("plan_step", plan_node)
    graph.add_node("route_step", route_node)
    graph.add_node("crawl_step", crawl_node)
    graph.add_node("analyze_step", analyze_node)
    graph.add_node("respond_step", respond_node)

    graph.add_edge(START, "plan_step")
    graph.add_edge("plan_step", "route_step")
    graph.add_conditional_edges("route_step", route_decision, {
        "crawl": "crawl_step",
        "analyze": "analyze_step",
        "respond": "respond_step",
    })
    graph.add_edge("crawl_step", "analyze_step")
    graph.add_edge("analyze_step", "respond_step")
    graph.add_edge("respond_step", END)

    return graph.compile()


# Compiled graph singleton
agent_graph = build_graph()


# ── Public API ───────────────────────────────────────────────────────

async def run(
    query: str,
    session_id: str,
    messages: list[dict[str, str]] | None = None,
) -> AsyncGenerator[dict[str, Any], None]:
    """Run the agent and stream results.

    Yields dicts with {type: "status"|"token"|"sources"|"end", data: ...}
    """
    initial_state: AgentState = {
        "query": query,
        "messages": messages or [],
        "plan": "",
        "route": "",
        "crawl_results": {},
        "analysis": "",
        "response": "",
        "sources": [],
        "session_id": session_id,
    }

    yield {"type": "status", "data": "Planning research approach..."}

    # Run through the graph
    final_state = None
    async for event in agent_graph.astream(initial_state, stream_mode="values"):
        final_state = event

        # Emit status updates as the graph progresses
        if event.get("plan") and not event.get("route"):
            yield {"type": "status", "data": "Routing to best approach..."}
        elif event.get("route") == "crawl" and not event.get("crawl_results"):
            yield {"type": "status", "data": "Initiating crawl..."}
        elif event.get("route") in ("search", "analyze") and not event.get("analysis"):
            yield {"type": "status", "data": "Searching indexed data..."}

    if final_state:
        # Emit sources
        if final_state.get("sources"):
            yield {"type": "sources", "data": final_state["sources"]}

        # Stream the final response token by token
        response_text = final_state.get("response", "")
        if response_text:
            # Simulate token-by-token for non-streaming graph output
            words = response_text.split(" ")
            for i, word in enumerate(words):
                token = word if i == 0 else f" {word}"
                yield {"type": "token", "data": token}

    yield {"type": "end", "data": None}


async def run_streaming(
    query: str,
    session_id: str,
    messages: list[dict[str, str]] | None = None,
) -> AsyncGenerator[dict[str, Any], None]:
    """Run with true streaming from Claude in the respond step.

    Falls back to run() but replaces the respond node with streaming.
    """
    # For true streaming, we use the RAG pipeline directly
    from backend.analysis.rag import stream_rag

    yield {"type": "status", "data": "Searching and analyzing..."}

    async for chunk in stream_rag(query):
        if chunk["type"] == "sources":
            yield {"type": "sources", "data": chunk["data"]}
        elif chunk["type"] == "token":
            yield {"type": "token", "data": chunk["data"]}

    yield {"type": "end", "data": None}


def _severity_label(severity: int) -> str:
    if severity >= 8:
        return "critical"
    if severity >= 6:
        return "high"
    if severity >= 4:
        return "medium"
    if severity >= 2:
        return "low"
    return "info"
