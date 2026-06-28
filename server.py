
# %%
from fastapi import FastAPI

# %%
# 1. Install langgraph if you haven't already
from langchain_openrouter import ChatOpenRouter
from langgraph.prebuilt import create_react_agent


# %% [markdown]
# #  Create a prompt template
# 

# %%
from langchain_core.prompts import ChatPromptTemplate
# Create a prompt template
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful assistant with access to a database."),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])

# %% [markdown]
# Initialize your LLM and Tool
# 
# 

# %%
llm = ChatOpenRouter(
    model="google/gemini-2.5-flash",
    api_key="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",
    max_tokens=4000
)


# %% [markdown]
# # 1. Setup Database
# 

# %%
# 1. Setup Database
import sqlite3
db_path = "my_data.db"
conn = sqlite3.connect(db_path, check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, content TEXT)")
conn.commit()

# %% [markdown]
# # 2.Tool defining

# %%
from langchain_core.tools import tool
import json
@tool
def add_record(content: str) -> str:
    """Adds a new record to the database. Use this when the user wants to save information."""
    try:
        conn.execute("INSERT INTO records (content) VALUES (?)", (content,))
        conn.commit()
        # Return specific details so the agent knows exactly what happened
        return f"Successfully added record: '{content}' to the database."
    except Exception as e:
        return f"Failed to add record. Error: {str(e)}"

@tool
def fetch_all_records() -> str:
    """Fetches and returns all records from the database as a string."""
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM records")
        rows = cursor.fetchall()
        
        if not rows:
            return "The database is currently empty."

        records_list = [dict(row) for row in rows]
        # Ensure we are returning the JSON string here
        result = json.dumps({"records": records_list})
        return result 
        
    except Exception as e:
        # If an error happens, return the error message as a string
        # so the function doesn't return None
        return f"SQL ERROR: {str(e)}"
import json
import faiss
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")

cached_records = []
cached_index = None


def refresh_memory():
    global cached_records, cached_index

    raw_data = ask_agent(
        "Return all meeting records as a JSON array of strings only. No explanation."
    )

    cached_records = json.loads(raw_data)

    if not cached_records:
        cached_index = None
        return

    embeddings = model.encode(cached_records).astype("float32")

    dimension = embeddings.shape[1]

    cached_index = faiss.IndexFlatL2(dimension)
    cached_index.add(embeddings)

    print("Memory refreshed!")


@tool
def search_meeting(query: str) -> str:
    """Searches for the most similar meeting."""

    global cached_index

    if cached_index is None:
        refresh_memory()

    if cached_index is None:
        return "No meetings found."

    query_vec = model.encode([query]).astype("float32")

    distances, indices = cached_index.search(query_vec, 1)

    match_index = int(indices[0][0])

    return cached_records[match_index]    
# %%
from langchain.agents import create_agent
from langgraph.prebuilt import create_react_agent
tools = [add_record, fetch_all_records,search_meeting];
agent = create_agent(llm, tools);
agent_executor = create_react_agent(llm, tools);

# %% [markdown]
# # 4. Invoke the agent
# 

# %%
def ask_agent(query):
    response = agent_executor.invoke({"messages": [("user", query)]})
    print("Agent Response:", response["messages"][-1].content)
    return response["messages"][-1].content


# %%
from fastapi import FastAPI, Body
app=FastAPI();

from pydantic import BaseModel

# 1. Define the expected data structure
class RecordRequest(BaseModel):
    content: str

# 2. Use the model in your endpoint
@app.post("/add")
def add_record_endpoint(request: RecordRequest):
    # Call your tool function
    result = ask_agent(f"Save this record: {request.content}")
    return {"status": result}

@app.get("/get")
def get_record():
    # Call the agent
    agent_answer = ask_agent("Return all meeting records as a JSON array of strings only. No explanation.");
    print(f"DEBUG: Data type is {type(agent_answer)}")
    # Ensure a dictionary is always returned
    return {"records": agent_answer if agent_answer else "No records found."}

# %%
# %%
@app.get("/")
def read_root():
    return {"message": "Database API is running!"}
from pydantic import BaseModel

class SearchRequest(BaseModel):
    query: str

@app.post("/search")
def search(request: SearchRequest):
    record = search_meeting_impl(request.query)

    if record is None:
        return {
            "found": False
        }

    return {
        "found": True,
        "id": record["id"],
        "content": record["content"]
    }

    