"""
LangGraph application that connects to MCP server via HTTP transport.

Connects to MCP server running on http://127.0.0.1:8000/mcp
"""
import asyncio
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages
from typing import TypedDict, List, Annotated
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_mcp_adapters.client import MultiServerMCPClient

# MCP server configuration
MCP_SERVER_URL = "http://127.0.0.1:8000/mcp"

mcp_servers = {
    "math-server": {
        "url": MCP_SERVER_URL,
        "transport": "streamable_http",
    }
}

# Initialize MCP client
mcp_client = MultiServerMCPClient(mcp_servers)

# Load tools from MCP server
async def load_tools():
    """Load tools from MCP server."""
    tools = await mcp_client.get_tools()
    return tools

# Initialize tools synchronously
try:
    tools = asyncio.run(load_tools())
    print(f"✓ Connected to MCP server at {MCP_SERVER_URL}")
    print(f"✓ Loaded {len(tools)} tools:")
    for tool in tools:
        print(f"  - {tool.name}: {tool.description[:60] if tool.description else 'No description'}...")
except Exception as e:
    print(f"✗ Error connecting to MCP server: {e}")
    print(f"Make sure the MCP server is running on {MCP_SERVER_URL}")
    tools = []

if not tools:
    print("Warning: No tools loaded. The agent will run without tools.")

llm = ChatOllama(model="llama3.2")
tool_node = ToolNode(tools) if tools else None


class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]


def agent(state: AgentState):
    """Agent node that decides whether to use tools or respond."""
    messages = state["messages"]
    
    # Add system message if it's the first message
    if len(messages) == 1 and not any(isinstance(msg, SystemMessage) for msg in messages):
        if tools:
            tool_names = [t.name for t in tools]
            system_msg = SystemMessage(content=f"""You are a helpful assistant with access to tools.
You have access to these tools: {', '.join(tool_names)}.
Use these tools when the user asks you to perform operations that match the tool capabilities.
For general questions (definitions, explanations, general knowledge), answer directly without using any tools.""")
        else:
            system_msg = SystemMessage(content="You are a helpful assistant. Answer questions directly.")
        messages = [system_msg] + messages
    
    if tools:
        response = llm.bind_tools(tools).invoke(messages)
    else:
        response = llm.invoke(messages)
    return {"messages": [response]}


def should_continue(state: AgentState) -> str:
    """Determine if we should call tools or end."""
    if not tools:
        return "end"
    
    messages = state["messages"]
    last_message = messages[-1]
    
    # If the last message has tool calls, route to tools
    if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
        return "tools"
    # Otherwise, we're done
    return "end"


graph = StateGraph(AgentState)

graph.add_node("agent", agent)
if tools:
    graph.add_node("tools", tool_node)

graph.set_entry_point("agent")

if tools:
    graph.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END
        }
    )
    graph.add_edge("tools", "agent")
else:
    graph.add_edge("agent", END)

app = graph.compile()


if __name__ == "__main__":
    # Use async invocation since MCP tools are async
    async def run_app():
        result = await app.ainvoke({
            "messages": [HumanMessage(content="substract 25 and 4?")]
        })
        return result
    
    result = asyncio.run(run_app())
    print(result["messages"][-1].content)
