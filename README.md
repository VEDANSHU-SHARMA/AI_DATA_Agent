# AI Data Agent

A local data agent built with LangGraph, Ollama, PostgreSQL and Streamlit. A router sends each request to one of two agents:

- **SQL agent:** turns a question into SQL, checks it with an LLM judge, runs it in a read-only session and explains the result.
- **ETL agent:** extracts data from an API, or transforms CSV, JSON and Parquet files with pandas.

## Features

- Chat UI showing the route and the generated SQL
- Upload, preview, transform and download files
- Fetch data from an API link
- Add a file to PostgreSQL, view table rows and delete uploaded tables

## Structure

- `ui/` screen code (calls the API)
- `api/` FastAPI endpoints
- `agents/` router, SQL and ETL workflows
- `utils/` database, file, ETL and model logic
- `models/` state and output schemas
- `data/` sample and generated files

## Setup

1. `uv sync`
2. `ollama pull qwen2.5:7b` and `ollama pull qwen3.5:9b`
3. Create `.env` with `host`, `port`, `user`, `password` and `database`.
4. `uv run utils/feeddb.py` (this empties and reloads the five sample tables).

## Run

- UI (needs both, in two terminals):
  1. `uv run uvicorn api.main:app --reload`
  2. `uv run streamlit run ui/app.py`
- API docs: `http://localhost:8000/docs` (no login, keep it local)
- Command line: set the question in `main.py`, then `uv run main.py`

## Limitations

- Generated pandas code runs without a sandbox, so use it only on your own machine.
- API extraction needs a `results` key in the response.
- No chat memory between questions.
- Answers can be wrong, so verify important results.
