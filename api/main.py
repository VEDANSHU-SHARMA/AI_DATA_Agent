# API for the data agent. It only calls code from agents/, utils/ and models/.

import json
import sys
import time
from pathlib import Path

# Add the project root so "agents", "utils" and "models" can be imported
sys.path.append(str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse
from langchain_core.messages import HumanMessage

from agents.data_agent import data_agent
from models.api_schema import AskRequest, AskResponse, FetchRequest, TableRequest
from utils.db_upload import add_to_database, delete_table, list_tables, read_table
from utils.file_tools import (
    DATA_DIR,
    FILE_TYPES,
    fetch_api,
    list_data_files,
    new_outputs,
    read_data_file,
    save_upload,
)

app = FastAPI(title="AI Data Agent API")


# Returns the full path only for data files inside data/ (blocks paths like ../.env)
def data_path(name):
    path = (DATA_DIR / name).resolve()
    if not path.is_relative_to(DATA_DIR) or path.suffix.lower() not in FILE_TYPES or not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return path


# Checks that the API is running
@app.get("/health")
def health():
    return {"status": "ok"}


# Sends a question to the router
@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    start = time.time()
    try:
        response = data_agent.invoke(
            {"messages": [HumanMessage(content=request.question)], "route_response": ""}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    last = response["messages"][-1]
    return AskResponse(
        route=response["route_response"],
        answer=last.content,
        sql=last.additional_kwargs.get("sql"),
        files=[f.relative_to(DATA_DIR).as_posix() for f in new_outputs(start)],
    )


# Data files inside data/
@app.get("/files")
def files():
    return list_data_files()


# Upload a CSV, JSON or Parquet file
@app.post("/files")
def upload_file(file: UploadFile):
    if Path(file.filename).suffix.lower() not in FILE_TYPES:
        raise HTTPException(status_code=400, detail="Only CSV, JSON or Parquet files")
    return {"file": save_upload(file.filename, file.file.read())}


# Download a data file
@app.get("/files/{name:path}")
def download_file(name: str):
    path = data_path(name)
    return FileResponse(path, filename=path.name)


# Row count, columns and first 100 rows of a file
@app.get("/preview/{name:path}")
def preview_file(name: str):
    path = data_path(name)
    try:
        df = read_data_file(path)
        return {
            "total": len(df),
            "columns": [str(c) for c in df.columns],
            "rows": json.loads(df.head(100).to_json(orient="records", date_format="iso")),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Fetch data from an API link into data/extract
@app.post("/fetch")
def fetch(request: FetchRequest):
    try:
        return {"file": fetch_api(request.url)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Database tables with row counts and columns
@app.get("/tables")
def tables():
    try:
        return list_tables()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Add a data file to PostgreSQL as a new upload_ table
@app.post("/tables")
def create_table(request: TableRequest):
    path = data_path(request.file)
    try:
        return {"table": add_to_database(read_data_file(path), path.name)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# First 100 rows of a table
@app.get("/tables/{name}")
def table_rows(name: str):
    try:
        df = read_table(name)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    return jsonable_encoder(df.astype(object).where(df.notna(), None).to_dict("records"))


# Delete an uploaded table (the five original tables are refused)
@app.delete("/tables/{name}")
def remove_table(name: str):
    try:
        delete_table(name)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"deleted": name}
