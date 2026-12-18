import json
import logging
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

import httpx

from services.models import LLMMessage
from tools.executor import execute_tool
from tools.registry import TOOLS

logger = logging.getLogger(__name__)

# Max LLM rounds per reply, so a model can't loop on tool calls forever.
MAX_TOOL_ROUND = 5


@dataclass()
class ToolCallBuilder:
    """Rebuilds one tool call from pieces streamed in `delta.tool_calls`.

    Streamed tool calls arrive in chunks, grouped by `index`, similar to:
        delta {tool_calls: [{index 0, id "call_x1", function {name "get_hn_digest", arguments ""}}]}
        delta {tool_calls: [{index 0, function {arguments "{\"limit\": "}}]}
        delta {tool_calls: [{index 0, function {arguments "5}"}}]}
    """

    tool_id: str | None = None
    name: str | None = None
    arguments: str = ""

    def add(self, tool_piece: dict[str, Any]) -> None:
        """Merges one streamed piece: sets `id`/`name` when present, appends `arguments`."""
        tool_id = tool_piece.get("id")
        if tool_id:
            self.tool_id = tool_id
        fn = tool_piece.get("function") or {}
        fn_name = fn.get("name")
        if fn_name:
            self.name = fn_name
        arguments = fn.get("arguments") or ""
        self.arguments += arguments

    def to_message_dict(self) -> dict[str, Any]:
        """Returns this call as one entry of the assistant message's `tool_calls` list.

        `arguments` stays a raw JSON string.
        """
        return {
            "id": self.tool_id,
            "type": "function",
            "function": {"name": self.name, "arguments": self.arguments},
        }


class LLMService:
    def __init__(self, base_url: str):
        self.base_url = base_url

    async def stream_llm(
        self,
        model: str | None = None,
        temperature: float | None = None,
        messages: list[LLMMessage] | None = None,
    ) -> AsyncIterator[str]:
        """Streams a reply from the LLM, running tool calls in between as needed.

        Each round streams one completion:
            - text is yielded as soon as it arrives,
            - tool-call pieces are collected.

        If the model asked for tools:
            - they run after the stream closes,
            - their results are appended as `tool` messages and a new round starts.

        Stops when a round has no tool calls, or after MAX_TOOL_ROUND
        rounds (yields an error message).

        Tool errors don't raise: they are sent to the model as the tool result.
        The caller's `messages` list is not modified.
        """
        logger.info("Sending request to %s", self.base_url)

        model = model or "qwen4-35b-a3b-q5"
        temperature = temperature if temperature is not None else 0.9

        messages = list(messages) if messages is not None else []

        payload = {
            "model": model,
            "messages": [m.model_dump(exclude_none=True) for m in messages or []],
            "chat_template_kwargs": {"enable_thinking": False},
            "stream": True,
            "temperature": temperature,
            "tools": TOOLS,
        }

        async with httpx.AsyncClient(timeout=30) as client:
            for _ in range(MAX_TOOL_ROUND):
                builders: dict[int, ToolCallBuilder] = {}
                # To store fully streamed llm response.
                text = ""

                async with client.stream(
                    "POST", self.base_url, json=payload
                ) as response:
                    async for line in response.aiter_lines():
                        logger.info(line)
                        # Parse response.

                        # Skip if string doesn't start with data, doesn't match SSE.
                        if not line or not line.startswith("data: "):
                            continue
                        data_str = line[6:]

                        # Check for SSE done mark, stream is finished.
                        if data_str == "[DONE]":
                            break

                        data = json.loads(data_str)

                        # Look for choices, that's what the llm returns,
                        # can contain text or tool calls for example.
                        choices = data.get("choices")
                        if not choices:
                            continue

                        choice = choices[0]

                        # Streamed responses carry the new part in "delta".
                        delta = choice.get("delta") or {}
                        content = delta.get("content")

                        # If there is content, store it for later and yield it,
                        # this is the llm response it needs to be displayed to the users
                        # as soon as we can.
                        if content:
                            text += content
                            yield content

                        # Collect the tool calls pieces.
                        for piece in delta.get("tool_calls") or []:
                            builders.setdefault(piece["index"], ToolCallBuilder()).add(
                                piece
                            )

                # Tools run after the stream closes, we need the full arguments list:
                # meaning we must consume the full stream.

                # If there are no tool call requests we are done.
                if not builders:
                    return

                # Build tool call invocation.
                calls = []
                for i in sorted(builders):
                    b = builders[i]
                    if not b.name:
                        logger.warning("Dropping tool call without a name: %s", b)
                        continue
                    if not b.tool_id:
                        # Make sure all call have an id so we can match them.
                        b.tool_id = f"call_{i}"
                    calls.append(b)

                if not calls:
                    return

                # Adds the model turn and the tool calls to the messages.
                messages.append(
                    LLMMessage(
                        role="assistant",
                        content=text or None,
                        tool_calls=[c.to_message_dict() for c in calls],
                    )
                )

                # Now execute tool calls.
                for c in calls:
                    # Names were filtered above; this only narrows str | None for ty.
                    if c.name:
                        result: str
                        try:
                            result = await execute_tool(
                                name=c.name, inputs=json.loads(c.arguments or "{}")
                            )
                        except Exception as e:
                            # We always want to send a result to the llm even errors.
                            # It will take decision based on it.
                            logger.exception("Tool %s failed", c.name)
                            result = f"Error: {e}"

                        # Add tool call result to messages list.
                        messages.append(
                            LLMMessage(
                                role="tool",
                                tool_call_id=c.tool_id,
                                content=result,
                            )
                        )

                # Update the messages payload for the next turn with current messages.
                payload["messages"] = [
                    m.model_dump(exclude_none=True) for m in messages
                ]

            logger.warning("Stopped after %d tool rounds", MAX_TOOL_ROUND)
            yield "Sorry, I couldn't finish that."
