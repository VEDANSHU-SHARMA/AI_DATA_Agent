# Screen code only: every action is a request to the API (api/main.py)

from urllib.parse import quote

import requests
import streamlit as st

API_URL = "http://localhost:8000"

st.title("AI Data Agent")


# Sends one request to the API and raises a readable error if it fails
def api(method, path, **kwargs):
    try:
        response = requests.request(method, API_URL + path, timeout=600, **kwargs)
    except requests.ConnectionError:
        raise RuntimeError("The API is not running. Start it with: uv run uvicorn api.main:app --reload")
    if not response.ok:
        try:
            raise RuntimeError(response.json()["detail"])
        except (ValueError, KeyError):
            raise RuntimeError(response.text)
    return response


# Preview of one data file plus its download button
def show_file(name, key):
    preview = api("GET", f"/preview/{quote(name)}").json()
    st.caption(f"{preview['total']} rows, {len(preview['columns'])} columns")
    st.dataframe(preview["rows"])
    content = api("GET", f"/files/{quote(name)}").content
    st.download_button(f"Download {name.split('/')[-1]}", content, name.split("/")[-1], key=key)


# Stop early if the API is not running
try:
    api("GET", "/health")
except RuntimeError as e:
    st.error(str(e))
    st.stop()

# ---------- Sidebar: upload, API link, file list ----------
with st.sidebar:
    st.header("Upload file")
    uploaded = st.file_uploader("Choose a file", type=["csv", "json", "parquet"])

# Send a new upload once and select it
if uploaded and st.session_state.get("last_upload") != uploaded.file_id:
    try:
        result = api("POST", "/files", files={"file": (uploaded.name, uploaded.getvalue())}).json()
        st.session_state.selected = result["file"]
        st.session_state.last_upload = uploaded.file_id
    except RuntimeError as e:
        st.error(f"Upload failed: {e}")

with st.sidebar:
    with st.form("api_form"):
        url = st.text_input("Paste API link", placeholder="https://...")
        fetch = st.form_submit_button("Fetch data")

if fetch and url:
    try:
        st.session_state.selected = api("POST", "/fetch", json={"url": url}).json()["file"]
    except RuntimeError as e:
        st.error(f"Could not fetch data: {e}")

names = api("GET", "/files").json()
selected = (
    st.sidebar.selectbox("Select file", names, index=None, placeholder="Choose a file", key="selected")
    if names else None
)

# ---------- Selected file: preview, add to database, edit ----------
file_task = None

if selected:
    file_name = selected.split("/")[-1]
    try:
        with st.expander(f"Preview: {file_name}", expanded=True):
            show_file(selected, key="preview_download")

        if st.button("Add to database"):
            try:
                table = api("POST", "/tables", json={"file": selected}).json()["table"]
                st.success(f"Added as table '{table}'. Ask about it in the chat box below.")
            except RuntimeError as e:
                st.error(f"Not added: {e}")

        # The user types only the task, the app adds the paths
        with st.form("file_task"):
            task = st.text_input("What should I do with this file?", placeholder="keep the first 5 rows")
            save_as = st.selectbox("Save as", ["csv", "json", "parquet"])
            run = st.form_submit_button("Run")
        if run and task:
            hidden = f"Transform the file data/{selected}: {task}. Save as {save_as} in data/transform"
            file_task = (f"{file_name}: {task}", hidden)
    except RuntimeError as e:
        st.error(f"Could not read this file: {e}")


# ---------- Sidebar: database tables (after "Add to database" so new tables show) ----------
def delete_table(table):
    try:
        api("DELETE", f"/tables/{quote(table)}")
    except RuntimeError as e:
        st.error(f"Not deleted: {e}")


view = None
with st.sidebar:
    st.header("Database tables")
    try:
        summary = api("GET", "/tables").json()
        for item in summary:
            with st.expander(f"{item['table']} ({item['rows']} rows)"):
                st.dataframe(item["columns"])

        view = st.selectbox("View rows", [t["table"] for t in summary], index=None, placeholder="Choose a table")

        uploads = [t["table"] for t in summary if t["table"].startswith("upload_")]
        if uploads:
            target = st.selectbox("Delete uploaded table", uploads, index=None, placeholder="Choose a table")
            if target and st.checkbox(f"Yes, permanently delete {target}", key=f"sure_{target}"):
                st.button("Delete", on_click=delete_table, args=(target,))
    except RuntimeError as e:
        st.error(f"Could not load tables: {e}")

if view:
    with st.expander(f"Table: {view} (first 100 rows)", expanded=True):
        try:
            st.dataframe(api("GET", f"/tables/{quote(view)}").json())
        except RuntimeError as e:
            st.error(f"Could not read this table: {e}")

# ---------- Chat ----------
if "chat" not in st.session_state:
    st.session_state.chat = []


# Draws one message; "$" is escaped so amounts are not shown as math
def show(message):
    with st.chat_message(message["role"]):
        if message.get("route"):
            st.caption(f"Route: {message['route'].upper()}")
        st.markdown(message["text"].replace("$", "\\$"))
        if message.get("sql"):
            with st.expander("SQL used"):
                st.code(message["sql"], language="sql")
        # Files created by this request
        for name in message.get("files", []):
            try:
                show_file(name, key=f"{id(message)}-{name}")
            except RuntimeError:
                st.caption(f"{name} is no longer available")


for message in st.session_state.chat:
    show(message)

question = st.chat_input("Ask a question...")
shown = question

# A file task replaces the chat question; the user sees only the short text
if file_task:
    shown, question = file_task

if question:
    user_message = {"role": "user", "text": shown}
    st.session_state.chat.append(user_message)
    show(user_message)

    with st.spinner("Thinking..."):
        try:
            result = api("POST", "/ask", json={"question": question}).json()
            reply = {
                "role": "assistant",
                "route": result["route"],
                "text": result["answer"],
                "sql": result["sql"],
                "files": result["files"],
            }
        except RuntimeError as e:
            reply = {"role": "assistant", "text": f"Error: {e}"}

    st.session_state.chat.append(reply)
    show(reply)
