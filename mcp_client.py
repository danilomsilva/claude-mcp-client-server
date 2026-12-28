"""The MCP client: starts an MCP server, connects to it, and cleans up afterwards."""

import asyncio
from contextlib import AsyncExitStack

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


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
        await client.session().send_ping()
        print("Connected to the MCP server")


if __name__ == "__main__":
    asyncio.run(main())
