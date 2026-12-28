"""A stand-in for Claude, so the chat app runs with no API key and no cost.

It isn't an AI: it follows a few simple rules. But it takes the same input and gives back the
same kind of reply as the real Claude API, so the rest of the app can't tell the difference.
"""

import re
from types import SimpleNamespace
from uuid import uuid4

DOC_ID = r"[\w-]+\.(?:md|pdf|docx|txt)"
EDIT = re.compile(rf"(?:change|replace) (.+?) (?:to|with) (.+?) in (?:the )?@?({DOC_ID})", re.IGNORECASE)
ATTACHED = re.compile(r'<document id=".+?">\n(.*?)\n</document>', re.DOTALL)
FORMAT = re.compile(r"in Markdown.*<document_id>\n(.+?)\n</document_id>", re.DOTALL)

HELP = (
    "I'm a simple stand-in for Claude, so I only understand questions like these:\n"
    "  What is in report.pdf?\n"
    "  What is in @report.pdf?\n"
    "  Change 20m to 30m in report.pdf\n"
    "  /format report.pdf"
)


class FakeClaude:
    def __init__(self):
        self.messages = self  # So it's called like the real one: claude.messages.create(...)

    async def create(self, *, model: str, max_tokens: int, tools: list, messages: list):
        latest = messages[-1]["content"]

        # Formatting takes several steps, so check how far we are since the prompt was sent.
        start = max(i for i, message in enumerate(messages) if isinstance(message["content"], str))
        if prompt := FORMAT.search(messages[start]["content"]):
            return self._format(prompt[1], messages[start + 1 :])

        # The app has just sent tool results, so turn them into an answer.
        if isinstance(latest, list):
            return self._answer("\n".join(result["content"] for result in latest))

        # Otherwise it's a question, so decide whether a tool would help.
        if edit := EDIT.search(latest):
            old, new, doc_id = edit.groups()
            calls = [("edit_document", {"doc_id": doc_id, "old_str": old, "new_str": new})]
        elif attached := ATTACHED.findall(latest):
            return self._answer("\n".join(attached))  # Already in the message, so no tool is needed.
        else:
            calls = [("read_doc_contents", {"doc_id": doc_id}) for doc_id in re.findall(DOC_ID, latest)]

        # Like the real Claude, only ask for tools the app said it has.
        available = {tool["name"] for tool in tools}
        calls = [call for call in calls if call[0] in available]
        return self._use_tools(calls) if calls else self._answer(HELP)

    def _format(self, doc_id: str, steps: list):
        """Read the document, save a Markdown version, then reply with that version."""
        if not steps:
            return self._use_tools([("read_doc_contents", {"doc_id": doc_id})])

        tool_use, result = steps[-2]["content"][0], steps[-1]["content"][0]
        if result["is_error"]:
            return self._answer(result["content"])
        if tool_use.name == "edit_document":
            return self._answer(tool_use.input["new_str"])

        text = result["content"]
        if text.startswith("# "):
            return self._answer(text)  # It's already in Markdown.
        title = doc_id.rsplit(".", 1)[0].capitalize()
        markdown = f"# {title}\n\n- {text}"
        return self._use_tools([("edit_document", {"doc_id": doc_id, "old_str": text, "new_str": markdown})])

    def _answer(self, text: str):
        return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text=text)])

    def _use_tools(self, calls: list):
        blocks = [
            SimpleNamespace(type="tool_use", id=f"toolu_{uuid4().hex}", name=name, input=tool_input)
            for name, tool_input in calls
        ]
        return SimpleNamespace(stop_reason="tool_use", content=blocks)
