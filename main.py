"""The chat app: sends your questions to Claude, and lets Claude use the MCP server's tools."""

import asyncio
import os

import anthropic
from dotenv import load_dotenv
from mcp import McpError

from fake_claude import FakeClaude
from mcp_client import MCPClient

load_dotenv()  # Optional: a .env file with ANTHROPIC_API_KEY switches to the real Claude.

MODEL = os.getenv("CLAUDE_MODEL") or "claude-opus-5-6"


async def run_tool(client: MCPClient, tool_use) -> dict:
    """Run the tool Claude asked for, and wrap the output in the format Claude expects."""
    print(f"  [client -> server] run {tool_use.name} {tool_use.input}")
    result = await client.call_tool(tool_use.name, tool_use.input)
    print(f"  [server -> client] {'error' if result.isError else 'result'}")
    return {
        "type": "tool_result",
        "tool_use_id": tool_use.id,
        "content": "\n".join(block.text for block in result.content if block.type == "text"),
        "is_error": bool(result.isError),
    }


async def ask(claude: anthropic.AsyncAnthropic | FakeClaude, client: MCPClient, messages: list) -> str:
    """Send the conversation to Claude, running tools until Claude has its answer."""
    tools = [
        {"name": tool.name, "description": tool.description or "", "input_schema": tool.inputSchema}
        for tool in await client.list_tools()
    ]

    print(f"  [app -> Claude] your question, plus {len(tools)} tools it can use")
    while True:
        response = await claude.messages.create(
            model=MODEL, max_tokens=16000, tools=tools, messages=messages
        )
        if response.stop_reason not in ("end_turn", "tool_use"):
            raise RuntimeError(f"Claude stopped early: {response.stop_reason}")

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            print("  [Claude -> app] the answer")
            return "\n".join(block.text for block in response.content if block.type == "text")

        print("  [Claude -> app] please run a tool for me")
        results = [await run_tool(client, block) for block in response.content if block.type == "tool_use"]
        messages.append({"role": "user", "content": results})
        print("  [app -> Claude] the tool results")


async def add_mentions(client: MCPClient, question: str) -> str:
    """Add the contents of every @mentioned document, so Claude needs no tool to read it."""
    if "@" not in question:
        return question

    for doc_id in await client.read_resource("docs://documents"):
        if f"@{doc_id}" in question:
            print(f"  [client -> server] read resource docs://documents/{doc_id}")
            text = await client.read_resource(f"docs://documents/{doc_id}")
            question += f'\n\n<document id="{doc_id}">\n{text}\n</document>'
    return question


async def run_command(client: MCPClient, command: str) -> list:
    """Turn a command like `/format report.pdf` into the messages of that prompt."""
    name, *values = command[1:].split() or [""]
    prompts = {prompt.name: prompt for prompt in await client.list_prompts()}
    names = [arg.name for arg in prompts[name].arguments or []] if name in prompts else []

    if name not in prompts or len(values) != len(names):
        print("Commands you can use:")
        for prompt in prompts.values():
            inputs = "".join(f" <{arg.name}>" for arg in prompt.arguments or [])
            print(f"  /{prompt.name}{inputs}: {prompt.description}")
        return []

    print(f"  [client -> server] get prompt {name} {values}")
    prompt_messages = await client.get_prompt(name, dict(zip(names, values)))
    return [{"role": message.role, "content": message.content.text} for message in prompt_messages]


async def main():
    use_real_claude = bool(os.getenv("ANTHROPIC_API_KEY"))
    claude = anthropic.AsyncAnthropic() if use_real_claude else FakeClaude()
    messages = []  # The whole conversation: Claude gets all of it with every request.

    async with MCPClient(command="uv", args=["run", "mcp_server.py"]) as client:
        print(f"Chatting with {MODEL if use_real_claude else 'a stand-in for Claude'}. Type 'quit' to stop.")
        print("Type @ to see the documents you can mention, or / to see the commands.")
        while True:
            try:
                question = input("\n> ").strip()
            except EOFError:
                break
            if question.lower() == "quit":
                break
            if not question:
                continue
            if question == "@":
                print("\n".join(f"  @{doc_id}" for doc_id in await client.read_resource("docs://documents")))
                continue

            so_far = len(messages)
            try:
                if question.startswith("/"):
                    new_messages = await run_command(client, question)
                    if not new_messages:
                        continue
                    messages.extend(new_messages)
                else:
                    messages.append({"role": "user", "content": await add_mentions(client, question)})
                print("\n" + await ask(claude, client, messages))
            except anthropic.AuthenticationError:
                print("Claude rejected the API key. Check ANTHROPIC_API_KEY in .env.")
                break
            except (anthropic.APIError, McpError, RuntimeError) as error:
                del messages[so_far:]  # Forget the failed question, so the chat can carry on.
                print(f"Something went wrong: {error}")


if __name__ == "__main__":
    asyncio.run(main())
