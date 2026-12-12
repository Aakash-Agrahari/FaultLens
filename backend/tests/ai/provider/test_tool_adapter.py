import json
from types import SimpleNamespace

import pytest

from app.ai.providers.base import ToolCall
from app.ai.providers.tool_adapter import (
    convert_tools_to_groq_format,
    parse_groq_tool_calls,
)


def test_convert_single_tool_to_groq_format():
    tools = [
        {
            "name": "search_logs",
            "description": "Search incident logs",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string"}
                },
                "required": ["keyword"],
            },
        }
    ]

    result = convert_tools_to_groq_format(tools)

    assert len(result) == 1
    assert result[0]["type"] == "function"
    assert result[0]["function"]["name"] == "search_logs"
    assert result[0]["function"]["description"] == "Search incident logs"
    assert result[0]["function"]["parameters"] == tools[0]["parameters"]


def test_convert_multiple_tools_to_groq_format():
    tools = [
        {
            "name": "search_logs",
            "description": "Search logs",
            "parameters": {"type": "object", "properties": {}},
        },
        {
            "name": "get_incident",
            "description": "Get incident details",
            "parameters": {"type": "object", "properties": {}},
        },
    ]

    result = convert_tools_to_groq_format(tools)

    assert len(result) == 2
    assert result[0]["function"]["name"] == "search_logs"
    assert result[1]["function"]["name"] == "get_incident"


def test_convert_empty_tools_returns_none():
    assert convert_tools_to_groq_format(None) is None
    assert convert_tools_to_groq_format([]) is None


def test_convert_tool_uses_default_values():
    tools = [
        {
            "name": "get_status",
        }
    ]

    result = convert_tools_to_groq_format(tools)

    assert result[0]["function"]["name"] == "get_status"
    assert result[0]["function"]["description"] == ""
    assert result[0]["function"]["parameters"] == {
        "type": "object",
        "properties": {},
    }


def test_parse_single_groq_tool_call():
    raw_calls = [
        SimpleNamespace(
            id="call_123",
            function=SimpleNamespace(
                name="search_logs",
                arguments='{"keyword": "database timeout"}',
            ),
        )
    ]

    result = parse_groq_tool_calls(raw_calls)

    assert len(result) == 1
    assert isinstance(result[0], ToolCall)
    assert result[0].id == "call_123"
    assert result[0].name == "search_logs"
    assert result[0].arguments == {
        "keyword": "database timeout"
    }


def test_parse_multiple_groq_tool_calls():
    raw_calls = [
        SimpleNamespace(
            id="call_1",
            function=SimpleNamespace(
                name="search_logs",
                arguments='{"keyword": "timeout"}',
            ),
        ),
        SimpleNamespace(
            id="call_2",
            function=SimpleNamespace(
                name="get_incident",
                arguments='{"incident_id": "INC-101"}',
            ),
        ),
    ]

    result = parse_groq_tool_calls(raw_calls)

    assert len(result) == 2
    assert result[0].name == "search_logs"
    assert result[1].name == "get_incident"
    assert result[0].arguments == {"keyword": "timeout"}
    assert result[1].arguments == {"incident_id": "INC-101"}


def test_parse_dictionary_arguments():
    raw_calls = [
        SimpleNamespace(
            id="call_123",
            function=SimpleNamespace(
                name="search_logs",
                arguments={"keyword": "database"},
            ),
        )
    ]

    result = parse_groq_tool_calls(raw_calls)

    assert result[0].arguments == {"keyword": "database"}


def test_parse_empty_tool_calls():
    assert parse_groq_tool_calls(None) == []
    assert parse_groq_tool_calls([]) == []


def test_parse_unsupported_argument_type():
    raw_calls = [
        SimpleNamespace(
            id="call_123",
            function=SimpleNamespace(
                name="search_logs",
                arguments=None,
            ),
        )
    ]

    result = parse_groq_tool_calls(raw_calls)

    assert result[0].arguments == {}


def test_parse_malformed_json_arguments():
    raw_calls = [
        SimpleNamespace(
            id="call_123",
            function=SimpleNamespace(
                name="search_logs",
                arguments='{"keyword": ',
            ),
        )
    ]

    with pytest.raises(json.JSONDecodeError):
        parse_groq_tool_calls(raw_calls)
