#!/usr/bin/env python
# coding: utf-8


# In[2]:


from fastapi import FastAPI
from dotenv import load_dotenv
import os

load_dotenv()

# In[3]:


# 1. Install langgraph if you haven't already
from langchain_openrouter import ChatOpenRouter
from langgraph.prebuilt import create_react_agent


# #  Create a prompt template
# 

# In[4]:


from langchain_core.prompts import ChatPromptTemplate
# Create a prompt template
prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful assistant with access to a database."),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])


# Initialize your LLM and Tool
# 
# 

# In[5]:


llm = ChatOpenRouter(
    model="google/gemini-2.5-flash",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    max_tokens=4000
)


# # 1. Setup Database
# 

# In[6]:


# 1. Setup Database
import sqlite3
db_path = "my_data.db"
conn = sqlite3.connect(db_path, check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, content TEXT)")
conn.commit()


# # 2.Tool defining
# # Reffresh memory:load records

# In[ ]:


import json
import faiss
from sentence_transformers import SentenceTransformer
from langchain_core.tools import tool

cached_records = []
cached_index = None

def refresh_memory():
    global cached_records, cached_index

    conn.row_factory = sqlite3.Row

    rows = conn.execute(
        "SELECT id, content FROM records"
    ).fetchall()

    cached_records = [dict(row) for row in rows]

    if not cached_records:
        cached_index = None
        return

    texts = [row["content"] for row in cached_records]
    model = SentenceTransformer("all-MiniLM-L6-v2")

    embeddings = model.encode(texts).astype("float32")

    dimension = embeddings.shape[1]

    cached_index = faiss.IndexFlatL2(dimension)

    cached_index.add(embeddings)

    print("Memory refreshed!")


#  Search Meeting
# 

# In[ ]:


@tool
def search_meeting(query: str) -> str:
    """Searches for the most similar meeting."""

    global cached_index

    if cached_index is None:
        refresh_memory()

    if cached_index is None:
        return "No meetings found."
    model = SentenceTransformer("all-MiniLM-L6-v2")

    query_vec = model.encode([query]).astype("float32")

    distances, indices = cached_index.search(query_vec, 1)

    match_index = int(indices[0][0])

    return cached_records[match_index],match_index


# # Search Meeting Implementation
# 

# In[35]:


def search_meeting_impl(query):

    if cached_index is None:
        refresh_memory()

    if cached_index is None:
        return None
    model = SentenceTransformer("all-MiniLM-L6-v2")
    query_vec = model.encode([query]).astype("float32")

    distances, indices = cached_index.search(query_vec, 1)

    idx = int(indices[0][0])

    return cached_records[idx]


# Delete the meeting

# In[52]:


@tool
def delete_meeting(query: str) -> str:
    """Delete the closest meeting."""
    try:
        
        record = search_meeting_impl(query);
        print(record);
        print(type(record));

        if record is None:
            return "No meeting found."

        cursor =conn.execute(
        "DELETE FROM records WHERE id=?",
        (record["id"],))
        conn.commit()
        print("Rows deleted:", cursor.rowcount)
        refresh_memory()
        print("Deleted Record:",record);
        return f"Deleted '{record}'"
    except Exception as e:
        print(e)
        raise e


# Add New Meeting

# In[11]:


#add new record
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



# Fetches all meeting

# In[59]:


#fetch all the records
import json

@tool
def fetch_all_records() -> str:
    """Fetches and returns all records from the database as a string."""
    try:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT content FROM records")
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


# # 3.Bind tools to the agent

# In[60]:


from langchain.agents import create_agent
from langgraph.prebuilt import create_react_agent
tools = [add_record, fetch_all_records,search_meeting,delete_meeting];

agent_executor = create_react_agent(llm, tools);


# # 4. Invoke the agent
# 

# In[57]:


def ask_agent(query):
    response = agent_executor.invoke({"messages": [("user", query)]})
    return response["messages"][-1].content


# # 5.Test it

# In[61]:


#ask_agent("Please Give all the records from the database")


# In[ ]:





# In[55]:




# In[ ]:
print("hello")

# In[ ]:


from fastapi import FastAPI, Body
app=FastAPI();

from pydantic import BaseModel

# 1. Define the expected data structure
class RecordRequest(BaseModel):
    content: str

# 2. Use the model in your endpoint
#add new record
@app.post("/add")
def add_record_endpoint(request: RecordRequest):
    # Call your tool function
    result = ask_agent(f"Save this record: {request.content}")
    return {"status": result}

#find all the meetings
@app.get("/get")
def get_record():
    # Call the agent
    agent_answer = ask_agent("Return all meeting records as a JSON array of strings only. No explanation.");
    print(f"DEBUG: Data type is {type(agent_answer)}")
    # Ensure a dictionary is always returned
    return {"records": agent_answer if agent_answer else "No records found."}



# In[68]:

#root command
@app.get("/")
def read_root():
    return {"message": "Database API is running!"}
from pydantic import BaseModel

class SearchRequest(BaseModel):
    query: str
#search for the giving meeting
@app.post("/search")
def search(request: SearchRequest):
    record = search_meeting_impl(request.query)

    if record is None:
        return {
            "found": False
        }

    return {
        
        record["content"]
    }
#delete  a  record
@app.post("/delete")
def search(request: SearchRequest):
    record = ask_agent(f"Delete a meeting:${request.query} ")

    if record is None:
        return {
            "found": False
        }

    return{
        
        f"Record deleted successfully {record}"
    }

