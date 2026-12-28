"""The MCP client: starts an MCP server, connects to it, and cleans up afterwards."""

import asyncio
import json
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import CallToolResult, Prompt, PromptMessage, Tool
from pydantic import AnyUrl


class MCPClient:
    """Use it as `async with MCPClient(...) as client:` so the connection always closes."""

    def __init__(self, command: str, args: list[str]):
        self._server = StdioServerParameters(command=command, args=args)
        self._session: ClientSession | None = None
        self._cleanup = AsyncExitStack()

    async def connect(self):
        # Start the server as a separate process and talk to it over stdio.
        read, write = await self._cleanup.enter_async_context(stdio_client(self._server))
        self._session = await self._cleanup.enter_async_context(ClientSession(read, write))
        await self._session.initialize()

    def session(self) -> ClientSession:
        if self._session is None:
            raise ConnectionError("Not connected to the MCP server. Call connect() first.")
        return self._session

    async def list_tools(self) -> list[Tool]:
        """Ask the server which tools it has."""
        result = await self.session().list_tools()
        return result.tools

    async def call_tool(self, tool_name: str, tool_input: dict) -> CallToolResult:
        """Ask the server to run one tool with these inputs."""
        return await self.session().call_tool(tool_name, tool_input)

    async def read_resource(self, uri: str):
        """Read a resource: JSON comes back as Python data, anything else as text."""
        result = await self.session().read_resource(AnyUrl(uri))
        resource = result.contents[0]
        if resource.mimeType == "application/json":
            return json.loads(resource.text)
        return resource.text

    async def list_prompts(self) -> list[Prompt]:
        """Ask the server which prompts it has."""
        result = await self.session().list_prompts()
        return result.prompts

    async def get_prompt(self, prompt_name: str, args: dict[str, str]) -> list[PromptMessage]:
        """Get a prompt's messages, with these arguments filled in."""
        result = await self.session().get_prompt(prompt_name, args)
        return result.messages

    async def close(self):
        self._session = None
        await self._cleanup.aclose()

    async def __aenter__(self):
        try:
            await self.connect()
        except BaseException:
            await self.close()
            raise
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.close()


# Quick test: run `uv run mcp_client.py`.
async def main():
    async with MCPClient(command="uv", args=["run", "mcp_server.py"]) as client:
        for tool in await client.list_tools():
            print(f"{tool.name}: {tool.description}")

        result = await client.call_tool("read_doc_contents", {"doc_id": "report.pdf"})
        print("\nreport.pdf:", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
