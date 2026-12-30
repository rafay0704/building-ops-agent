"""The same tools, offered through MCP (one standard plug for AI apps).

   any AI app  <-- MCP -->  this server  -->  our search, our database
"""

import os

from mcp.server import MCPServer

from app.search import search

# The role comes from the server's settings. It is not a tool input, so no AI can choose it.
ROLE = os.getenv("OPS_ROLE", "tenant")  # no setting = the least power

server = MCPServer("building-ops", log_level="ERROR")


@server.tool()
def search_docs(query: str) -> str:
    """Search the company documents."""
    return "\n".join(f"[{h.source}] {h.content}" for h in search(query, ROLE)) or "Nothing found."


@server.tool()
def create_ticket(location: str, problem: str) -> str:
    """Open a maintenance ticket."""
    return f"Ticket opened for {location}: {problem}"


if __name__ == "__main__":
    server.run()  # talks over stdin/stdout, so the AI app starts this file itself
