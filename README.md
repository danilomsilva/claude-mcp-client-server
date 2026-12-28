# Introduction to Model Context Protocol: learn by building

Hands-on route through the Claude Academy course [Introduction to Model Context Protocol](https://academy.claude.com/courses/introduction-to-model-context-protocol) (10 lessons plus a quiz).

**What we build:** a command-line chatbot that works with documents through MCP. We write both sides: the server and the client. The course offers a starter project, but we build everything from scratch.

```
You  →  main.py (chat app + Claude)  →  mcp_client.py (MCP client)  →  mcp_server.py (MCP server)  →  documents
```

**How each step works:** explain a small piece, build it, run it, then tick the box and push.

## Introduction

- [x] **1. [Introducing MCP](https://academy.claude.com/courses/introduction-to-model-context-protocol/introducing-mcp)** Explain what MCP adds and how it differs from tool use
- [ ] **2. [MCP clients](https://academy.claude.com/courses/introduction-to-model-context-protocol/mcp-clients)** Trace one question through the app, client, server and Claude
- [ ] Mini-quiz 1

## Hands-on with MCP servers

**3. [Defining tools with MCP](https://academy.claude.com/courses/introduction-to-model-context-protocol/defining-tools-with-mcp)**

- [ ] Set up the project: Python environment, `"mcp[cli]<2"` (the course uses version 1 of the SDK) and `.gitignore`
- [ ] Create `mcp_server.py` with six in-memory documents
- [ ] Add the `read_doc_contents` tool
- [ ] Add the `edit_document` tool

**4. [The server inspector](https://academy.claude.com/courses/introduction-to-model-context-protocol/the-server-inspector)**

- [ ] Run both tools in the inspector, and check that an edit is still there on the next read
- [ ] Mini-quiz 2

## Connecting with MCP clients

**5. [Implementing a client](https://academy.claude.com/courses/introduction-to-model-context-protocol/implementing-a-client)**

- [ ] Create `mcp_client.py`: connect to the server and clean up afterwards
- [ ] Add `list_tools` and `call_tool`
- [ ] Create `main.py`: a chat loop where Claude can use the tools (needs an Anthropic API key in `.env`)

**6. [Defining resources](https://academy.claude.com/courses/introduction-to-model-context-protocol/defining-resources)**

- [ ] Add a direct resource, `docs://documents`, that lists the documents
- [ ] Add a templated resource, `docs://documents/{doc_id}`, that returns one document

**7. [Accessing resources](https://academy.claude.com/courses/introduction-to-model-context-protocol/accessing-resources)**

- [ ] Add `read_resource` to the client
- [ ] Mention a document with `@` in the chat to add its contents to the message

**8. [Defining prompts](https://academy.claude.com/courses/introduction-to-model-context-protocol/defining-prompts)**

- [ ] Add a `format` prompt that rewrites a document in Markdown

**9. [Prompts in the client](https://academy.claude.com/courses/introduction-to-model-context-protocol/prompts-in-the-client)**

- [ ] Add `list_prompts` and `get_prompt` to the client
- [ ] Run the prompt with `/format` in the chat
- [ ] Mini-quiz 3

## Assessment and wrap up

- [ ] Full practice quiz covering all the lessons
- [ ] **[Final assessment on MCP](https://academy.claude.com/courses/introduction-to-model-context-protocol/final-assessment-on-mcp)** Pass the course quiz
- [ ] **10. [MCP review](https://academy.claude.com/courses/introduction-to-model-context-protocol/mcp-review)** Recap who controls tools, resources and prompts
