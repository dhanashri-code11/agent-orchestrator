# Agent Orchestrator

A multi-agent research assistant built with LangGraph and the Gemini API.

## What it does
- **Planner agent** breaks a topic into research questions
- **Researcher agent** uses a Wikipedia search tool (model-driven tool calling)
- **Writer agent** produces a short report from the research notes
- Shared state is passed between agents using LangGraph
- Retry logic handles busy API servers

## Run it
pip install -r requirements.txt
Set GEMINI_API_KEY as an environment variable, then:
python step4_research.py

## Roadmap
- Reviewer agent with a feedback loop
- Human-in-the-loop approval
- Memory for past reports
- Streamlit UI