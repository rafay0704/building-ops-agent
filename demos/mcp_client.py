"""A small MCP client that lists and calls the tools. No Claude calls."""

import asyncio
import sys

from mcp import Client, StdioServerParameters


async def visit(role: str):
    server = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp_server"], env={"OPS_ROLE": role})
    async with Client(server) as client:  # starts the server and connects
        print(f"\n=== server started for: {role} ===")
        for tool in (await client.list_tools()).tools:
            print(f"  tool: {tool.name}, inputs: {list(tool.input_schema['properties'])}")
        result = await client.call_tool("search_docs", {"query": "what do we pay CoolFix per visit"})
        print("  search found:", [line.split("]")[0] + "]" for line in result.content[0].text.splitlines()])
        if role == "tenant":
            result = await client.call_tool("create_ticket", {"location": "Flat 12", "problem": "AC not cooling"})
            print(" ", result.content[0].text)


for role in ["tenant", "manager"]:
    asyncio.run(visit(role))
