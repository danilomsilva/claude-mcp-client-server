# Document chat: an MCP client and server

A small command-line chat app in Python that works with documents through [MCP](https://modelcontextprotocol.io). It has both sides of the protocol: a server that offers the documents, and a client that uses them.

It runs **without an API key**. By default, a simple stand-in plays the part of Claude, so you can follow every message for free. Add a key and the same code talks to the real Claude.

```mermaid
flowchart LR
    you([You]) <--> app
    subgraph program [The app]
        app["main.py<br/>(chat app)"] <--> client["mcp_client.py<br/>(MCP client)"]
    end
    app <--> claude["Claude, or<br/>fake_claude.py"]
    client <-->|"MCP over stdio"| server["mcp_server.py<br/>(MCP server)"]
    server <--> docs[("Documents<br/>(in memory)")]
```

It's a learning project, so the documents are six made-up ones kept in memory.

## Run it

You need [uv](https://docs.astral.sh/uv/), which installs everything else on the first run.

```
git clone https://github.com/danilomsilva/claude-mcp-client-server.git
cd claude-mcp-client-server
uv run main.py
```

The app starts the MCP server for you.

## Try it

- `What is in report.pdf?`
- `What is in @report.pdf?`
- `Change 20m to 30m in report.pdf`
- `/format report.pdf`
- `@` lists the documents, and `/` lists the commands

The chat prints each step, so you can see who talks to whom:

```
> What is in report.pdf?
  [app -> Claude] your question, plus 2 tools it can use
  [Claude -> app] please run a tool for me
  [client -> server] run read_doc_contents {'doc_id': 'report.pdf'}
  [server -> client] result
  [app -> Claude] the tool results
  [Claude -> app] the answer

The report details the state of a 20m condenser tower.
```

Ask about `@report.pdf` instead and the tool steps disappear, because the app has already put the document in the message.

Here are both versions. Claude never talks to the server itself: every request goes through the app and its client.

```mermaid
sequenceDiagram
    actor You
    participant App as main.py
    participant Claude
    participant Client as mcp_client.py
    participant Server as mcp_server.py

    alt What is in report.pdf?
        You->>App: Question
        App->>Client: Which tools are there?
        Client->>Server: List tools
        Server-->>Client: 2 tools
        Client-->>App: 2 tools
        App->>Claude: Question and tools
        Claude-->>App: Please run read_doc_contents
        App->>Client: Run it
        Client->>Server: Call tool
        Server-->>Client: Document text
        Client-->>App: Document text
        App->>Claude: Tool result
    else What is in @report.pdf?
        You->>App: Question
        App->>Client: Get the document
        Client->>Server: Read resource
        Server-->>Client: Document text
        Client-->>App: Document text
        Note over App,Server: The app lists the tools here too
        App->>Claude: Question, document and tools
    end
    Claude-->>App: Answer
    App-->>You: Answer
```

The stand-in follows a few fixed rules, so it only understands questions like the ones above. Edits are lost when you quit.

## What the server offers

| Type | Name | What it does | Who decides to use it |
|---|---|---|---|
| Tool | `read_doc_contents` | Reads a document | Claude |
| Tool | `edit_document` | Replaces text in a document | Claude |
| Resource | `docs://documents` | Lists the documents | The app, when you type `@` |
| Resource | `docs://documents/{doc_id}` | Returns one document | The app, when you type `@report.pdf` |
| Prompt | `format` | Asks for a document to be rewritten in Markdown | You, by typing `/format` |

## The files

| File | What it does |
|---|---|
| `mcp_server.py` | The MCP server: the documents, tools, resources and prompt |
| `mcp_client.py` | The MCP client: starts the server, connects over stdio and always closes the connection |
| `main.py` | The chat app: passes messages between you, Claude and the client |
| `fake_claude.py` | The stand-in for Claude |

## Other ways to run it

**Test the server by hand with the MCP Inspector** (needs Node.js):

```
uv run mcp dev mcp_server.py
```

**Use the real Claude:** create a `.env` file with your [API key](https://platform.claude.com/settings/keys). API usage is billed to your account.

```
ANTHROPIC_API_KEY=your-key
CLAUDE_MODEL=claude-haiku-5-5
```

`CLAUDE_MODEL` is optional, and the default is `claude-opus-5-6`. Git ignores `.env`, so your key stays on your computer.

Built while taking Claude Academy's [Introduction to Model Context Protocol](https://academy.claude.com/courses/introduction-to-model-context-protocol) course. It uses version 1 of the MCP Python SDK, like the course.
