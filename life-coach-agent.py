import asyncio
import streamlit as st
from agents import Agent, Runner, SQLiteSession, WebSearchTool

### agent ###
if "agent" not in st.session_state:
    st.session_state["agent"] = Agent(
        name="life-coach",
        instructions="""
        You are a life coach who encourages users.

        You have access to the following tools:
            - Web Search Tool: Use this when the user asks questions for motivational contents, self-development tips, and habit-forming advices that are not in your training data.
        """,
        tools=[
            WebSearchTool(),
        ]
    )
agent = st.session_state["agent"]

### session ###
if "session" not in st.session_state:
    st.session_state["session"] = SQLiteSession(
        "life-coach", 
        "life-coach-memory.db",
    )
session = st.session_state["session"]

### print history ###
async def print_history():
    messages = await session.get_items()

    for message in messages:
        if "role" in message:
            with st.chat_message(message["role"]):
                if message["role"] == "user":
                    st.write(message["content"])
                else:
                    if message["type"] == "message":
                        st.write(message["content"][0]["text"])

        if "type" in message:
            if message["type"] == "web_search_call":
                with st.chat_message("ai"):
                    st.write("🔎 Searched the web...")

asyncio.run(print_history())

### update status ###
def update_status(status_container, event):
    status_messages = {
        "response.web_search_call.completed": ("✅ Web search completed", "complete"),
        "response.web_search_call.in_progress": ("🔎 Starch web searching...", "running"),
        "response.web_search_call.searching": ("Web search in progress...", "running"),
        "response.completed": ("✅", "complete"),
    }

    if event in status_messages:
        label, state = status_messages[event]
        status_container.update(label=label, state=state)

### run agent ###
async def run_agent(message):
    with st.chat_message("ai"):
        status_container = st.status("⌛️", expanded=False)
        text_placeholder = st.empty()
        response = ""

        stream = Runner.run_streamed(agent, message, session=session)

        async for event in stream.stream_events():
            if event.type == "raw_response_event":
                update_status(status_container, event.data.type)

                if event.data.type == "response.output_text.delta":
                    response += event.data.delta
                    text_placeholder.write(response)

### prompt ###
prompt = st.chat_input(
    "Write a message for your assistant",
)
if prompt:
        with st.chat_message("human"):
            st.write(prompt)
        asyncio.run(run_agent(prompt))

### side bar ###
with st.sidebar:
    reset = st.button("Reset memory")
    if reset:
        asyncio.run(session.clear_session())
    st.write(asyncio.run(session.get_items()))
