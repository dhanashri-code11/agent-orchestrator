import time
from typing import TypedDict

import requests
from google import genai
from google.genai import types
from langgraph.graph import StateGraph, START, END

from memory import save_report, past_reports

client = genai.Client()
MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]  # tried in order
MAX_AUTO_REVISIONS = 2


def ask(prompt: str, tools=None) -> str:
    """Call the model, retrying and falling back to another model if busy."""
    config = types.GenerateContentConfig(tools=tools) if tools else None
    for attempt in range(6):
        model = MODELS[attempt % len(MODELS)]
        try:
            return client.models.generate_content(
                model=model, contents=prompt, config=config
            ).text
        except Exception as e:
            print(f"[retry {attempt + 1} with {model}] {str(e)[:60]}")
            time.sleep(min(5 * (attempt + 1), 20))
    raise RuntimeError("Models unavailable, try again later")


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
    feedback: str
    auto_revisions: int
    approved: bool


# ---------- AGENTS ----------
def planner(state: State) -> dict:
    print("[planner running]")
    history = past_reports(3)
    memory_note = ""
    if history:
        topics = ", ".join(t for t, _, _ in history)
        memory_note = (
            f"\nYou have already researched these topics before: {topics}. "
            "Avoid repeating them and, if relevant, build on them."
        )
    plan = ask(
        f"You are a research planner. Break this topic into 3 short, "
        f"specific questions to investigate:\n{state['topic']}{memory_note}"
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
    extra = ""
    if state.get("feedback"):
        extra = (
            f"\n\nYour previous draft:\n{state['report']}\n\n"
            f"Revise it to address this feedback:\n{state['feedback']}"
        )
    report = ask(
        f"You are a writer. Write a short report (under 200 words) on "
        f"'{state['topic']}' using ONLY these research notes:\n"
        f"{state['notes']}{extra}"
    )
    return {"report": report}


def reviewer(state: State) -> dict:
    print("[reviewer running]")
    verdict = ask(
        "You are a strict reviewer. Check the report against the notes. "
        "Reply with exactly the word APPROVE if the report is accurate, "
        "clear and under 200 words. Otherwise reply with REVISE: followed "
        "by one or two specific fixes.\n\n"
        f"NOTES:\n{state['notes']}\n\nREPORT:\n{state['report']}"
    ).strip()
    if verdict.upper().startswith("APPROVE"):
        print("[reviewer: approved]")
        return {"feedback": ""}
    print(f"[reviewer: revision requested] {verdict[:150]}")
    return {"feedback": verdict,
            "auto_revisions": state.get("auto_revisions", 0) + 1}


def human(state: State) -> dict:
    print("\n--- DRAFT REPORT ---")
    print(state["report"])
    answer = input(
        "\nApprove? Type y to approve, or type feedback to revise: "
    ).strip()
    if answer.lower() in ("y", "yes"):
        return {"approved": True, "feedback": ""}
    return {"approved": False, "feedback": answer}


# ---------- ROUTING ----------
def after_review(state: State) -> str:
    if state["feedback"] and state["auto_revisions"] <= MAX_AUTO_REVISIONS:
        return "writer"
    return "human"


def after_human(state: State) -> str:
    return "done" if state["approved"] else "writer"


# ---------- GRAPH ----------
builder = StateGraph(State)
builder.add_node("planner", planner)
builder.add_node("researcher", researcher)
builder.add_node("writer", writer)
builder.add_node("reviewer", reviewer)
builder.add_node("human", human)

builder.add_edge(START, "planner")
builder.add_edge("planner", "researcher")
builder.add_edge("researcher", "writer")
builder.add_edge("writer", "reviewer")
builder.add_conditional_edges(
    "reviewer", after_review, {"writer": "writer", "human": "human"}
)
builder.add_conditional_edges(
    "human", after_human, {"writer": "writer", "done": END}
)
graph = builder.compile()

# ---------- RUN ----------
history = past_reports(3)
if history:
    print("Past topics in memory:")
    for t, _, created in history:
        print(f"  - {t} ({created})")

topic = input("\nTopic (press Enter for default): ").strip()
if not topic:
    topic = "How do neural networks learn?"

result = graph.invoke({
    "topic": topic, "feedback": "", "auto_revisions": 0, "approved": False,
})

print("\n--- FINAL APPROVED REPORT ---")
print(result["report"])

save_report(topic, result["report"])
print("\n[saved to memory]")