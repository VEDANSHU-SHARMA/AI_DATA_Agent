# File and API logic used by the UI (no screen code here)

from pathlib import Path

import pandas as pd

from utils.etl_tools import ETLTools

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FILE_TYPES = (".csv", ".json", ".parquet")


# Saves an upload and returns its path inside data/ (same name is replaced)
def save_upload(name, content):
    folder = DATA_DIR / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / Path(name).name
    path.write_bytes(content)
    return path.relative_to(DATA_DIR).as_posix()


# All data files, shown as paths like "transform/output.csv"
def list_data_files():
    return sorted(
        f.relative_to(DATA_DIR).as_posix()
        for f in DATA_DIR.rglob("*")
        if f.suffix.lower() in FILE_TYPES
    )


# Reads a CSV, JSON or Parquet file into a table
def read_data_file(path):
    file_type = path.suffix.lower()
    if file_type == ".parquet":
        return pd.read_parquet(path)
    if file_type == ".json":
        try:
            return pd.read_json(path)
        except ValueError:
            # JSON with one record per line
            return pd.read_json(path, lines=True)
    return pd.read_csv(path)


# Fetches API data into data/extract and returns the saved path (no model is used)
def fetch_api(url):
    try:
        result = ETLTools().extract_load(url.strip(), "data/extract", "csv")
    except KeyError:
        raise ValueError("This API has no 'results' list, so it is not supported yet.")
    if not result.startswith("Data successfully"):
        raise ValueError(result)
    return "extract/extracted_data.csv"


# Files written in data/transform after the given time
def new_outputs(start):
    return [f for f in (DATA_DIR / "transform").glob("*.*") if f.stat().st_mtime >= start - 1]
