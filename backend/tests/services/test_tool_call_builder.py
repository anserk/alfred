import json
from typing import Any

from services.llm import ToolCallBuilder

# Pieces as they arrive in `delta.tool_calls` for one streamed tool call.
HN_PIECES: list[dict[str, Any]] = [
    {
        "index": 0,
        "id": "call_x1",
        "type": "function",
        "function": {"name": "get_hn_digest", "arguments": ""},
    },
    {"index": 0, "function": {"arguments": '{"limit": '}},
    {"index": 0, "function": {"arguments": "5}"}},
]


def build(pieces: list[dict[str, Any]]) -> ToolCallBuilder:
    builder = ToolCallBuilder()
    for piece in pieces:
        builder.add(piece)
    return builder


def test_add_should_rebuild_call_from_streamed_pieces() -> None:
    # Act.
    builder = build(HN_PIECES)

    # Assert.
    assert builder.tool_id == "call_x1"
    assert builder.name == "get_hn_digest"
    assert builder.arguments == '{"limit": 5}'
    assert json.loads(builder.arguments) == {"limit": 5}


def test_add_should_handle_call_sent_in_a_single_piece() -> None:
    # Arrange.
    piece = {
        "index": 0,
        "id": "call_x1",
        "function": {"name": "summarize_url", "arguments": '{"url": "https://a.b"}'},
    }

    # Act.
    builder = build([piece])

    # Assert.
    assert builder.tool_id == "call_x1"
    assert builder.name == "summarize_url"
    assert json.loads(builder.arguments) == {"url": "https://a.b"}


def test_add_should_not_overwrite_id_and_name_with_empty_values() -> None:
    # Arrange.
    later_piece = {
        "index": 0,
        "id": None,
        "function": {"name": "", "arguments": " "},
    }

    # Act.
    builder = build([*HN_PIECES, later_piece])

    # Assert.
    assert builder.tool_id == "call_x1"
    assert builder.name == "get_hn_digest"
    assert builder.arguments == '{"limit": 5} '


def test_add_should_ignore_piece_without_function() -> None:
    # Act.
    builder = build([HN_PIECES[0], {"index": 0}, *HN_PIECES[1:]])

    # Assert.
    assert builder.name == "get_hn_digest"
    assert builder.arguments == '{"limit": 5}'


def test_add_should_treat_null_arguments_as_empty() -> None:
    # Arrange.
    piece = {
        "index": 0,
        "id": "call_x1",
        "function": {"name": "get_hn_digest", "arguments": None},
    }

    # Act.
    builder = build([piece])

    # Assert.
    assert builder.arguments == ""


def test_to_message_dict_should_return_openai_tool_call_entry() -> None:
    # Arrange.
    builder = build(HN_PIECES)

    # Act.
    actual = builder.to_message_dict()

    # Assert.
    assert actual == {
        "id": "call_x1",
        "type": "function",
        "function": {"name": "get_hn_digest", "arguments": '{"limit": 5}'},
    }


def test_to_message_dict_should_set_type_when_pieces_omit_it() -> None:
    # Arrange.
    pieces = [{**HN_PIECES[0]}, *HN_PIECES[1:]]
    del pieces[0]["type"]

    # Act.
    actual = build(pieces).to_message_dict()

    # Assert.
    assert actual["type"] == "function"
