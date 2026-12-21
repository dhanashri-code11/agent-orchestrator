# Agent Orchestrator

A multi-agent research assistant built with LangGraph and the Gemini API.

## What it does
- **Planner agent** breaks a topic into research questions
- **Researcher agent** uses a Wikipedia search tool (model-driven tool calling)
- **Writer agent** produces a short report from the research notes
- **Reviewer agent** checks the draft and sends it back to the writer if it needs fixes (capped revisions)
- **Human-in-the-loop approval**: you approve the report or give feedback
- **Memory**: approved reports are saved in SQLite, and the planner avoids repeating past topics
- Retry and model-fallback logic handles busy API servers

## Run it
```
pip install -r requirements.txt
```
Set `GEMINI_API_KEY` as an environment variable, then:
```
python step6_memory.py
```

## Roadmap
- [x] Reviewer agent with a feedback loop
- [x] Human-in-the-loop approval
- [x] Memory for past reports (SQLite)
- [ ] Streamlit UI