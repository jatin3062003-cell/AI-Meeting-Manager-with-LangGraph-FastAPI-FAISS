import streamlit as st
import requests
import pandas as pd
import json

SERVER_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Database AI Agent",
    page_icon="🤖",
    layout="wide"
)

# st.title("🤖 Database AI Agent")

# ---------------- Sidebar ---------------- #

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Choose an Operation",
    [
        "🏠 Home",
        "➕ Add Record",
        "🔍 Search Record",
        "📋 Fetch Records",
        "🔍 Delete Record"
    ]
)

st.sidebar.divider()

try:
    requests.get(SERVER_URL, timeout=2)
    st.sidebar.success("🟢 Backend Online")
except:
    st.sidebar.error("🔴 Backend Offline")


# ---------------- Add Record ---------------- #

if page == "➕ Add Record":

    st.header("➕ Add a New Record")

    content = st.text_area(
        "Enter meeting or record",
        height=150
    )

    if st.button("Save Record", use_container_width=True):

        if content.strip():

            response = requests.post(
                f"{SERVER_URL}/add",
                json={"content": content}
            )

            if response.status_code == 200:
                st.success("✅ Record Added Successfully")
            else:
                st.error(response.text)

        else:
            st.warning("Please enter some content.")


# ---------------- Fetch Records ---------------- #

elif page == "📋 Fetch Records":

        st.header("📋 All Meeting Records")

    
        response = requests.get(f"{SERVER_URL}/get")

        if response.status_code == 200:

            data = response.json()["records"]

            meetings = []

            # ---------------- Try JSON ---------------- #
            try:
                parsed = json.loads(data)

                # Case 1
                if isinstance(parsed, dict) and "records" in parsed:
                    meetings = [
                        r["content"] if isinstance(r, dict) else str(r)
                        for r in parsed["records"]
                    ]

                # Case 2
                elif isinstance(parsed, list):
                    meetings = [
                        r["content"] if isinstance(r, dict) else str(r)
                        for r in parsed
                    ]

            except Exception:

                # ---------------- Plain text fallback ---------------- #

                prefix = (
                    "I have fetched all the records from the database. "
                    "Here is the list of all the records:"
                )

                data = data.replace(prefix, "").strip()

                # Remove numbering like "1.", "2.", etc.
                import re

                data = re.sub(r"\d+\.\s*", "", data)

                # Split on common meeting beginnings
                meetings = re.split(
                    r"(?=Meeting|Team|There is one meeting)",
                    data
                )

                meetings = [
                    m.strip()
                    for m in meetings
                    if m.strip()
                ]

            # ---------------- Display ---------------- #

            if not meetings:
                st.info("No meeting records found.")

            else:
                for i, meeting in enumerate(meetings, start=1):

                    with st.container(border=True):
                        col1, col2 = st.columns([1, 10])

                        with col1:
                            st.markdown(f"### {i}")

                        with col2:
                            st.markdown("#### 📅 Meeting")
                            st.write(meeting)

        else:
            st.error(response.text)

    
# ---------------- Search ---------------- #

elif page == "🔍 Search Record":

    st.header("🔍 Semantic Search")

    query = st.text_input(
        "Search",
        placeholder="Let's sync on Friday..."
    )

    if st.button("Search", use_container_width=True):

        if query.strip():

            response = requests.post(
                f"{SERVER_URL}/search",
                json={"query": query}
            )

            if response.status_code == 200:

                result = response.json()

                st.success("Closest Match")

                st.info(result)

            else:

                st.error(response.text)

        else:
            st.warning("Enter a search query.")
# ---------------- Search ---------------- #

elif page == "🔍 Delete Record":

    st.header("🔍 Delete Record")

    query = st.text_input(
        "Delete",
        placeholder="Let's sync on Friday..."
    )

    if st.button("Delete", use_container_width=True):

        if query.strip():

            response = requests.post(
                f"{SERVER_URL}/delete",
                json={"query": query}
            )

            if response.status_code == 200:

                result = response.json()

        
                st.write("Record Deleted Succesfully")

            else:
                  
                st.error(response.text)

        else:
            st.warning("Enter a delete query.")

# ---------------- HOME ---------------- #
if page == "🏠 Home":

    st.title("🤖 Database AI Agent")
    st.caption("Semantic Search • LangGraph • FAISS • SQLite")

    st.divider()

    # ---------- Fetch Total Records ----------

    total_records = 0

    try:
        response = requests.get(f"{SERVER_URL}/get")

        if response.status_code == 200:
            data = response.json()["records"]

            try:
                parsed = json.loads(data)

                if isinstance(parsed, dict):
                    total_records = len(parsed["records"])
                elif isinstance(parsed, list):
                    total_records = len(parsed)

            except:
                import re

                meetings = re.findall(
                    r"(Meeting|Team|There is one meeting)",
                    data
                )

                total_records = len(meetings)

    except:
        pass

    # ---------- Metrics ----------

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("📄 Records", total_records)
    c2.metric("🤖 AI", "Online")
    c3.metric("🔍 Search", "FAISS")
    c4.metric("💾 DB", "SQLite")

    st.divider()

    left, right = st.columns([2, 1])

    # ---------- Left ----------

    with left:

        st.subheader("🚀 Quick Actions")

        st.info("➕ **Add Records**\n\nStore meetings inside the SQLite database.")

        st.info("🔍 **Semantic Search**\n\nSearch meetings using FAISS embeddings.")

        st.info("📋 **View Records**\n\nBrowse all stored meetings.")

        st.info("🗑 **Delete Records**\n\nDelete meetings using natural language.")

    # ---------- Right ----------

    with right:

        st.subheader("📊 System Status")

        st.success("🟢 Backend Connected")
        st.success("🟢 AI Agent Running")
        st.success("🟢 FAISS Index Ready")
        st.success("🟢 SQLite Connected")

    st.divider()

    st.subheader("📌 About This Project")

    st.write("""
This application combines **FastAPI**, **LangGraph**, **Gemini**, **FAISS**, and **SQLite**
to build an intelligent meeting management system.

Users can:

- ➕ Add meeting records
- 🔍 Search semantically
- 📋 Retrieve all meetings
- 🗑 Delete meetings using natural language
""")
