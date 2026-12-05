"""The prompts the MCP server offers."""

import asyncio
import re

from mcp.shared.memory import create_connected_server_and_client_session

from financedatabase.mcp_server import prompts_model


async def _get_prompts_and_tools(app):
    async with create_connected_server_and_client_session(app._mcp_server) as client:
        prompts = (await client.list_prompts()).prompts
        texts = {}
        for prompt in prompts:
            rendered = await client.get_prompt(prompt.name, {})
            texts[prompt.name] = rendered.messages[0].content.text
        tools = (await client.list_tools()).tools
    return prompts, texts, tools


def test_every_prompt_names_tools_and_parameters_that_exist(server) -> None:
    """Test that the calls each prompt names exist, with the parameters it passes."""
    prompts, texts, tools = asyncio.run(_get_prompts_and_tools(server.mcp))
    parameters = {tool.name: set(tool.inputSchema["properties"]) for tool in tools}

    assert [prompt.name for prompt in prompts] == [
        "find_peers",
        "screen_market",
        "find_etfs",
        "identify_symbols",
    ]
    for name, text in texts.items():
        assert "{" not in text.replace("{'", "").replace("'}", ""), name
        assert "Rules for the answer" in text, name
        for tool, arguments in re.findall(r"\b([a-z_]+) with ([^.:]+)", text):
            if tool not in parameters:
                continue
            for parameter in re.findall(r"\b([a-z_]+)=", arguments):
                assert parameter in parameters[tool], (name, tool, parameter)
        named = set(re.findall(r"\b([a-z_]+) with ", text)) & set(parameters)
        assert named, name


def test_a_prompt_fills_its_arguments_and_the_defaults_of_those_left_out() -> None:
    """Test that a given argument is used and an empty one takes its default."""
    prompt = prompts_model.create_prompts(
        [
            {
                "name": "screen",
                "description": "A screen.",
                "arguments": [
                    {
                        "name": "country",
                        "description": "A country.",
                        "default": "Japan",
                    },
                    {"name": "sector", "description": "A sector.", "default": "Energy"},
                ],
                "text": "Screen {sector} in {country}.",
            }
        ],
        rules="Read the notes.",
    )[0]

    assert [(argument.name, argument.required) for argument in prompt.arguments] == [
        ("country", False),
        ("sector", False),
    ]
    assert prompt.fn(country="Germany", sector=" ") == (
        "Screen Energy in Germany. Read the notes."
    )
