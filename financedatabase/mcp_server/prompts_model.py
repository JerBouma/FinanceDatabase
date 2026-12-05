"""Prompts Model"""

__docformat__ = "google"

from functools import partial

from mcp.server.fastmcp.prompts.base import Prompt, PromptArgument


def fill_prompt(text: str, defaults: dict[str, str], **arguments: object) -> str:
    """
    Fill the arguments into a prompt's text; an empty or missing one takes its default.

    Args:
        text (str): The text, with {name} where an argument goes.
        defaults (dict[str, str]): Per argument the text used when it is left out.
        **arguments (object): The arguments the client passed.

    Returns:
        str: The text with every argument filled in.
    """
    given = {
        name: str(value).strip()
        for name, value in arguments.items()
        if value is not None
    }
    return text.format(
        **{name: given.get(name) or default for name, default in defaults.items()}
    )


def create_prompts(prompts: list[dict], rules: str = "") -> list[Prompt]:
    """
    Create the prompts of the configuration: ready-made starts that name the calls to
    make in order.

    Args:
        prompts (list[dict]): Per prompt its name, title, description, arguments (each with
            a name, a description and a default) and text.
        rules (str): The text added to the end of every prompt.

    Returns:
        list[Prompt]: The prompts, in the order of the configuration.
    """
    created = []
    for prompt in prompts:
        arguments = prompt.get("arguments", [])
        created.append(
            Prompt(
                name=prompt["name"],
                title=prompt.get("title"),
                description=" ".join(prompt["description"].split()),
                arguments=[
                    PromptArgument(
                        name=argument["name"],
                        description=argument.get("description"),
                        required=False,
                    )
                    for argument in arguments
                ],
                fn=partial(
                    fill_prompt,
                    " ".join(f"{prompt['text']} {rules}".split()),
                    {
                        argument["name"]: str(argument.get("default", ""))
                        for argument in arguments
                    },
                ),
            )
        )
    return created
