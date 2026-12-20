import time
from typing import TypedDict

from google import genai
from langgraph.graph import StateGraph, START, END

client = genai.Client()
MODEL = "gemini-3.5-flash"  # use the same model name that worked in step 2


def ask(prompt: str) -> str:
    """Call the model, retrying if the server is busy."""
    for attempt in range(4):
        try:
            return client.models.generate_content(model=MODEL, contents=prompt).text
        except Exception as e:
            print(f"[retry {attempt + 1}] {str(e)[:80]}")
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("Model unavailable, try again later")


# The shared notebook that all agents read and write
class State(TypedDict):
    topic: str
    plan: str
    report: str


def planner(state: State) -> dict:
    print("[planner running]")
    plan = ask(
        f"You are a research planner. Break this topic into 3 short, "
        f"specific questions to investigate:\n{state['topic']}"
    )
    return {"plan": plan}


def writer(state: State) -> dict:
    print("[writer running]")
    report = ask(
        f"You are a writer. Using these questions as an outline, write a "
        f"short report (under 150 words) on '{state['topic']}':\n{state['plan']}"
    )
    return {"report": report}


# Build the graph: START -> planner -> writer -> END
builder = StateGraph(State)
builder.add_node("planner", planner)
builder.add_node("writer", writer)
builder.add_edge(START, "planner")
builder.add_edge("planner", "writer")
builder.add_edge("writer", END)
graph = builder.compile()

result = graph.invoke({"topic": "Impact of AI on healthcare in India"})

print("\n--- PLAN ---")
print(result["plan"])
print("\n--- REPORT ---")
print(result["report"])