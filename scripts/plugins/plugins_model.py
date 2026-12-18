"""Plugins Model"""

__docformat__ = "google"

import json
import re
import struct
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "chatgpt"
CONFIG = ROOT / "financedatabase" / "mcp_server" / "config.yaml"
ICON = ROOT / "financedatabase" / "mcp_server" / "mcpb" / "finance_database_icon.png"
SERVER = "https://financedatabase.jeroenbouma.com"
SCHEMA = "https://agent-plugins.org/schemas/1.0.0"
NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
SEMVER_PATTERN = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?")
COLOR_PATTERN = re.compile(r"#[0-9A-Fa-f]{6}")
URL_FIELDS = ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL")
LIMITS = {"displayName": 30, "shortDescription": 30, "longDescription": 4000}


def get_skill_name(prompt_name: str) -> str:
    """
    Get the skill directory and name of a server prompt: find_peers -> find-peers.

    Args:
        prompt_name (str): The prompt name.

    Returns:
        str: The skill name.
    """
    return prompt_name.replace("_", "-")


def create_numbered_steps(text: str) -> str:
    """
    Put each numbered step ("1. ", "2. ", ...) of a prompt in a paragraph of its own.

    Args:
        text (str): The prompt text on one line.

    Returns:
        str: The text with the steps and the closing instruction as paragraphs.
    """
    position, number = 0, 1
    while (found := text.find(f" {number}. ", position)) != -1:
        text = f"{text[:found]}\n\n{text[found + 1:]}"
        position = found + 3
        number += 1
    head, last = text[:position], text[position:]
    return head + last.replace(". Then ", ".\n\nThen ", 1)


def create_skill_text(prompt: dict, rules: str) -> str:
    """
    Create the SKILL.md of a server prompt: what it is for, the inputs to ask the user for,
    the calls to make in order and the rules every answer follows.

    Args:
        prompt (dict): The prompt of the configuration: name, title, description, arguments, text.
        rules (str): The rules added to the end of every prompt.

    Returns:
        str: The skill with its front matter.
    """
    arguments = prompt.get("arguments", [])
    defaults = {argument["name"]: argument.get("default", "") for argument in arguments}
    description = " ".join(prompt["description"].split())
    front = yaml.safe_dump(
        {
            "name": get_skill_name(prompt["name"]),
            "description": f"{description} Use when the user asks for this.",
        },
        sort_keys=False,
        width=1000,
        allow_unicode=True,
    )
    inputs = "\n".join(
        f"- `{argument['name']}`: {' '.join(argument['description'].split())}"
        for argument in arguments
    )
    example = "; ".join(
        f"{name} = {value}" for name, value in defaults.items() if value
    )
    if example:
        inputs += f"\n\nExample inputs when none are given: {example}."
    steps = " ".join(prompt["text"].split()).replace("{{", "{").replace("}}", "}")
    steps = re.sub(r"\{(\w+)\}", lambda match: f"<{match.group(1)}>", steps)
    steps = create_numbered_steps(steps)
    notes = " ".join(rules.split()).removeprefix("Rules for the answer: ")
    notes = notes[:1].upper() + notes[1:]
    title = prompt.get("title") or prompt["name"]
    return (
        f"---\n{front}---\n\n# {title}\n\n"
        "## Inputs\n\nAsk the user for these; when one is left out, use the example given.\n\n"
        f"{inputs}\n\n"
        "## Calls\n\nA call written as `equities with country='X'` is the tool `equities` with "
        f"that argument; the other values are its arguments.\n\n{steps}\n\n"
        f"## Rules for the answer\n\n{notes}\n"
    )


def create_prompt_skills() -> dict[str, str]:
    """
    Create the workflow skills from the prompts of the server, so they follow the server.

    Returns:
        dict[str, str]: The skill text per `skills/<name>/SKILL.md` path.
    """
    config = yaml.safe_load(CONFIG.read_text())
    rules = config.get("prompt_rules", "")
    return {
        f"skills/{get_skill_name(prompt['name'])}/SKILL.md": create_skill_text(
            prompt, rules
        )
        for prompt in config["prompts"]
    }


def get_package_files() -> dict[str, bytes]:
    """
    Get every file of the package, per path inside the ZIP (the plugin root is the ZIP root).

    Returns:
        dict[str, bytes]: The files.
    """
    package = {
        "plugin.json": (PLUGIN / "plugin.json").read_bytes(),
        "mcp.json": (PLUGIN / "mcp.json").read_bytes(),
        "skills/get-started/SKILL.md": (
            PLUGIN / "skills/get-started/SKILL.md"
        ).read_bytes(),
        "assets/logo.png": ICON.read_bytes(),
        "assets/icon.png": ICON.read_bytes(),
    }
    package.update(
        {path: text.encode() for path, text in create_prompt_skills().items()}
    )
    return package


def convert_to_codex(package: dict[str, bytes]) -> dict[str, bytes]:
    """
    Convert the package to the Codex format, which the submission accepts as well: the manifest
    in `.codex-plugin/plugin.json` without `$schema`, its interface at the root and the
    connection in `.mcp.json` without a transport type.

    Args:
        package (dict[str, bytes]): The package in the portable format.

    Returns:
        dict[str, bytes]: The package in the Codex format.
    """
    manifest = json.loads(package["plugin.json"])
    manifest.pop("$schema")
    extension = manifest.pop("extensions")["com.openai"]
    manifest["skills"] = "./skills/"
    manifest["mcpServers"] = "./.mcp.json"
    manifest["interface"] = extension.pop("interface")
    manifest["extensions"] = {"com.openai": extension}
    servers = json.loads(package["mcp.json"])["mcpServers"]
    for server in servers.values():
        server.pop("type")
    converted = {
        path: data
        for path, data in package.items()
        if path not in ("plugin.json", "mcp.json")
    }
    converted[".codex-plugin/plugin.json"] = (
        json.dumps(manifest, indent=2) + "\n"
    ).encode()
    converted[".mcp.json"] = (
        json.dumps({"mcpServers": servers}, indent=2) + "\n"
    ).encode()
    return converted


def get_png_size(data: bytes) -> tuple[int, int]:
    """
    Get the width and height of a PNG.

    Args:
        data (bytes): The PNG file.

    Returns:
        tuple[int, int]: The width and height in pixels.
    """
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG file")
    return struct.unpack(">II", data[16:24])


def get_contrast(first: str, second: str) -> float:
    """
    Get the WCAG contrast ratio of two #RRGGBB colours.

    Args:
        first (str): The first colour.
        second (str): The second colour.

    Returns:
        float: The ratio, 1 for equal colours and 21 for black on white.
    """

    def get_luminance(color: str) -> float:
        channels = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [
            c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
            for c in channels
        ]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    light, dark = sorted((get_luminance(first), get_luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def check_https(url: object, limit: int) -> bool:
    """
    Check that a value is an absolute HTTPS URL within the limit, without credentials or fragment.

    Args:
        url (object): The value.
        limit (int): The longest URL allowed.

    Returns:
        bool: Whether it is.
    """
    return (
        isinstance(url, str)
        and url.startswith("https://")
        and len(url) <= limit
        and "@" not in url.split("/")[2]
        and "#" not in url
    )


def validate_package(package: dict[str, bytes]) -> list[str]:
    """
    Check a package against the rules of the plugin submission.

    Args:
        package (dict[str, bytes]): The files of the package per path.

    Returns:
        list[str]: The problems found, empty when the package passes.
    """
    problems: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            problems.append(message)

    for path in package:
        check(
            not path.startswith("/")
            and ".." not in path.split("/")
            and "\\" not in path,
            f"unsafe path {path}",
        )
    try:
        manifest = json.loads(package["plugin.json"])
        mcp = json.loads(package["mcp.json"])
    except (KeyError, ValueError) as error:
        return [f"plugin.json or mcp.json missing or not JSON: {error}"]

    check(
        manifest.get("$schema") == f"{SCHEMA}/plugin.schema.json", "plugin.json $schema"
    )
    name = manifest.get("name", "")
    check(
        bool(NAME_PATTERN.fullmatch(name)) and len(name) <= 64,
        "name must be letters, digits, _ or -, at most 64",
    )
    check(bool(SEMVER_PATTERN.fullmatch(manifest.get("version", ""))), "version")
    check(0 < len(manifest.get("description", "")) <= 1024, "description 1-1024")
    author = manifest.get("author", {})
    check(0 < len(author.get("name", "")) <= 120, "author.name is required")
    check("url" not in author or check_https(author["url"], 2048), "author.url HTTPS")
    check("email" not in author, "author.email would be public: leave it out")
    check(check_https(manifest.get("homepage"), 2048), "homepage must be HTTPS")
    check(len(manifest.get("keywords", [])) <= 25, "at most 25 keywords")
    check(
        "hooks" not in json.dumps(manifest) and "apps" not in manifest,
        "no hooks or app references",
    )

    extension = manifest.get("extensions", {}).get("com.openai", {})
    interface = extension.get("interface", {})
    for field, limit in LIMITS.items():
        value = interface.get(field, "")
        check(
            0 < len(value) <= limit,
            f"interface.{field} must be 1-{limit} characters (is {len(value)})",
        )
    check(0 < len(interface.get("developerName", "")) <= 80, "developerName 1-80")
    check(
        "\n" not in interface.get("shortDescription", ""), "shortDescription: one line"
    )
    check(interface.get("category") == "Finance", "category")
    for field in URL_FIELDS:
        check(check_https(interface.get(field), 1024), f"interface.{field} HTTPS")
    prompts = interface.get("defaultPrompt", [])
    check(
        len(prompts) <= 3 and len(set(prompts)) == len(prompts),
        "at most 3 unique default prompts",
    )
    for prompt in prompts:
        check(0 < len(prompt) <= 128 and "@" not in prompt, f"prompt: {prompt[:30]}")
    for field, background in (("brandColor", "#FFFFFF"), ("brandColorDark", "#212121")):
        color = interface.get(field, "")
        if not isinstance(color, str) or not COLOR_PATTERN.fullmatch(color):
            problems.append(f"{field} format")
            continue
        check(get_contrast(color, background) >= 2, f"{field} contrast vs {background}")
    for field in ("logo", "composerIcon"):
        path = interface.get(field, "")
        data = package.get(path.removeprefix("./"))
        if not path.startswith("./") or data is None:
            problems.append(f"{field} {path} is not a file of the package")
            continue
        width, height = get_png_size(data)
        check(
            width == height and 48 <= width <= 4096 and len(data) <= 5 * 1024 * 1024,
            f"{field} must be square, 48-4096 px, at most 5 MiB",
        )

    onboarding = extension.get("onboardingSkill", "")
    check(onboarding.removeprefix("./") in package, "onboardingSkill file is missing")
    cases = extension.get("review", {}).get("test_cases", {})
    check(len(cases.get("positive", [])) == 5, "five positive test cases")
    check(len(cases.get("negative", [])) == 3, "three negative test cases")
    for case in cases.get("positive", []):
        keys = ("description", "prompt", "tools_triggered", "expected_behavior")
        check(
            all(case.get(key) for key in keys), f"incomplete: {case.get('description')}"
        )
    for case in cases.get("negative", []):
        check(
            all(case.get(key) for key in ("description", "prompt")),
            f"incomplete: {case.get('description')}",
        )
    for forbidden in ("test_credentials", "reviewer_instructions"):
        check(
            forbidden not in json.dumps(manifest),
            f"{forbidden} belongs in the dashboard",
        )

    servers = mcp.get("mcpServers", {})
    check(mcp.get("$schema") == f"{SCHEMA}/mcp.schema.json", "mcp.json $schema")
    check(len(servers) == 1, "exactly one MCP server")
    for server in servers.values():
        check(server.get("type") == "streamable-http", "server type")
        check(
            check_https(server.get("url"), 2048) and server["url"].startswith(SERVER),
            "server url must be the hosted server over HTTPS",
        )
        check("headers" not in server, "the server needs no headers")
        auth = server.get("extensions", {}).get("com.openai", {}).get("auth", {})
        check(auth == {"type": "none"}, "auth.type must be declared as none")

    skills = [path for path in package if path.startswith("skills/")]
    check(bool(skills), "at least one skill")
    names = []
    for path in skills:
        parts = path.split("/")
        check(
            len(parts) == 3 and parts[2] == "SKILL.md" and not parts[1].startswith("."),
            f"skill layout {path}",
        )
        match = re.match(r"---\n(.*?)\n---\n(.+)", package[path].decode(), re.S)
        if match is None:
            problems.append(f"{path} has no front matter and body")
            continue
        front = yaml.safe_load(match.group(1))
        check(front.get("name") == parts[1], f"{path} name must match its folder")
        check(0 < len(str(front.get("description", ""))) <= 1024, f"{path} description")
        check(len(f"{name}:{front.get('name', '')}") <= 64, f"{path} identity too long")
        check(bool(match.group(2).strip()), f"{path} body is empty")
        names.append(front.get("name"))
    check(len(names) == len(set(names)), "skill names are unique")
    return problems


def write_package(package: dict[str, bytes], output: Path) -> None:
    """
    Write a package as a ZIP with the plugin at its root and readable files.

    Args:
        package (dict[str, bytes]): The files per path.
        output (Path): The ZIP to write.
    """
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(package):
            entry = zipfile.ZipInfo(path, date_time=(2026, 1, 1, 0, 0, 0))
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, package[path], zipfile.ZIP_DEFLATED)
