"""
LangGraph application that connects to MCP server via HTTP transport.

This is a reference implementation. For HTTP MCP servers, you may need to use
the langchain-mcp-adapters package or handle session management more carefully.
"""

print("""
To connect to an HTTP MCP server, you have a few options:

1. Use langchain-mcp-adapters (recommended if available):
   pip install langchain-mcp-adapters
   
   Then use MultiServerMCPClient from langchain_mcp_adapters.client

2. Use the MCP Python client with streamable_http_client (current approach):
   - Requires proper session lifecycle management
   - Async context managers need to stay alive
   - Tools need to maintain session references

3. Direct HTTP calls (simplest but requires manual protocol handling):
   - Make JSON-RPC requests directly
   - Handle session IDs and protocol versioning
   - More control but more complexity

For your use case with HTTP at http://127.0.0.1:8000/mcp,
consider using the langchain-mcp-adapters package if it supports HTTP transport,
or modify your MCP server to use stdio transport for simpler integration.
""")

