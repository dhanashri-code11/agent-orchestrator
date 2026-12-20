import time
from typing import TypedDict

import requests
from google import genai
from google.genai import types
from langgraph.graph import StateGraph, START, END

client = genai.Client()
MODEL = "gemini-3.5-flash"  # same model name that worked before


def ask(prompt: str, tools=None) -> str:
    """Call the model (optionally with tools), retrying if the server is busy."""
    config = types.GenerateContentConfig(tools=tools) if tools else None
    for attempt in range(4):
        try:
            return client.models.generate_content(
                model=MODEL, contents=prompt, config=config
            ).text
        except Exception as e:
            print(f"[retry {attempt + 1}] {str(e)[:80]}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("Model unavailable, try again later")


# ---------- TOOL ----------
def search_wikipedia(query: str) -> str:
    """Search Wikipedia and return short summaries of the top matching pages."""
    print(f"[tool called: search_wikipedia('{query}')]")
    headers = {"User-Agent": "agent-orchestrator-learning/1.0"}
    r = requests.get(
        "https://en.wikipedia.org/w/api.php",
        params={"action": "query", "list": "search", "srsearch": query,
                "format": "json", "srlimit": 2},
        headers=headers, timeout=15,
    )
    hits = r.json()["query"]["search"]
    if not hits:
        return "No results found."
    results = []
    for h in hits:
        title = h["title"]
        s = requests.get(
            "https://en.wikipedia.org/api/rest_v1/page/summary/"
            + requests.utils.quote(title.replace(" ", "_")),
            headers=headers, timeout=15,
        )
        if s.ok:
            results.append(f"{title}: {s.json().get('extract', '')[:600]}")
    return "\n\n".join(results) or "No summaries available."


# ---------- SHARED STATE ----------
class State(TypedDict):
    topic: str
    plan: str
    notes: str
    report: str


# ---------- AGENTS ----------
def planner(state: State) -> dict:
    print("[planner running]")
    plan = ask(
        f"You are a research planner. Break this topic into 3 short, "
        f"specific questions to investigate:\n{state['topic']}"
    )
    return {"plan": plan}


def researcher(state: State) -> dict:
    print("[researcher running]")
    notes = ask(
        "You are a researcher. For each question below, use the "
        "search_wikipedia tool (try short, simple search terms) and write "
        "2-3 factual bullet points per question. Only use facts from the "
        f"search results.\n\nQuestions:\n{state['plan']}",
        tools=[search_wikipedia],
    )
    return {"notes": notes}


def writer(state: State) -> dict:
    print("[writer running]")
    report = ask(
        f"You are a writer. Write a short report (under 200 words) on "
        f"'{state['topic']}' using ONLY these research notes:\n{state['notes']}"
    )
    return {"report": report}


# ---------- GRAPH ----------
builder = StateGraph(State)
builder.add_node("planner", planner)
builder.add_node("researcher", researcher)
builder.add_node("writer", writer)
builder.add_edge(START, "planner")
builder.add_edge("planner", "researcher")
builder.add_edge("researcher", "writer")
builder.add_edge("writer", END)
graph = builder.compile()

result = graph.invoke({"topic": "How do neural networks learn?"})

print("\n--- NOTES ---")
print(result["notes"])
print("\n--- REPORT ---")
print(result["report"])