"""The document MCP server: lets Claude read and edit a few made-up documents."""

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.prompts import base
from pydantic import Field

mcp = FastMCP("DocumentMCP", log_level="ERROR")

# Made-up documents, kept in memory: edits are lost when the server restarts.
docs = {
    "deposition.md": "This deposition covers the testimony of Angela Smith, P.E.",
    "report.pdf": "The report details the state of a 20m condenser tower.",
    "financials.docx": "These financials outline the project's budget and expenditures.",
    "outlook.pdf": "This document presents the projected future performance of the system.",
    "plan.md": "The plan outlines the steps for the project's implementation.",
    "spec.txt": "These specifications define the technical requirements for the equipment.",
}


@mcp.tool(
    name="read_doc_contents",
    description="Read the contents of a document and return it as a string.",
)
def read_document(
    doc_id: str = Field(description="Id of the document to read, for example report.pdf"),
) -> str:
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    return docs[doc_id]


@mcp.tool(
    name="edit_document",
    description="Edit a document by replacing a string in its contents with a new string.",
)
def edit_document(
    doc_id: str = Field(description="Id of the document to edit, for example report.pdf"),
    old_str: str = Field(description="The text to replace. Must match exactly, including spaces."),
    new_str: str = Field(description="The new text to insert in place of the old text."),
) -> str:
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")
    if old_str not in docs[doc_id]:
        raise ValueError(f"Text not found in {doc_id}, so nothing was changed. Read the document and try again.")

    docs[doc_id] = docs[doc_id].replace(old_str, new_str)
    return f"Updated {doc_id}"


@mcp.resource("docs://documents", mime_type="application/json")
def list_docs() -> list[str]:
    """The ids of all the documents."""
    return list(docs)


@mcp.resource("docs://documents/{doc_id}", mime_type="text/plain")
def fetch_doc(doc_id: str) -> str:
    """The contents of one document."""
    if doc_id not in docs:
        raise ValueError(f"Doc with id {doc_id} not found")

    return docs[doc_id]


@mcp.prompt(
    name="format",
    description="Rewrites the contents of a document in Markdown.",
)
def format_document(
    doc_id: str = Field(description="Id of the document to format, for example report.pdf"),
) -> list[base.Message]:
    prompt = f"""
Rewrite this document in Markdown:

<document_id>
{doc_id}
</document_id>

Read the document first. Add headings, bullet points and tables where they help, but keep the meaning the same.
Save your version with the edit_document tool, then reply with the final document only, without explaining your changes.
"""
    return [base.UserMessage(prompt.strip())]


if __name__ == "__main__":
    mcp.run(transport="stdio")
