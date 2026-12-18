"""Plugins Model Tests"""

import json
import re
from pathlib import Path

import yaml

from scripts.plugins import plugins_controller, plugins_model

ROOT = Path(__file__).resolve().parents[1]


def _get_manifest(package: dict[str, bytes]) -> dict:
    return json.loads(package["plugin.json"])


def test_the_chatgpt_package_passes_the_submission_rules() -> None:
    """Test that the package as it is in the repository has no problems."""
    package = plugins_model.get_package_files()
    assert plugins_model.validate_package(package) == []
    assert "skills/get-started/SKILL.md" in package and "assets/logo.png" in package


def test_every_server_prompt_becomes_a_skill() -> None:
    """Test that the workflow skills follow the prompts of the server."""
    config = yaml.safe_load(plugins_model.CONFIG.read_text())
    skills = plugins_model.create_prompt_skills()
    assert sorted(skills) == sorted(
        f"skills/{prompt['name'].replace('_', '-')}/SKILL.md"
        for prompt in config["prompts"]
    )
    for text in skills.values():
        assert "{" not in text.replace("{'", "").replace("'}", ""), "unfilled argument"
        assert "## Calls" in text and "## Rules for the answer" in text
    assert (
        "filters={'country': '<country>', 'sector': '<sector>'}"
        in skills["skills/screen-market/SKILL.md"]
    )


def test_problems_are_found_before_the_upload() -> None:
    """Test that a long name, an HTTP link and a sign-in header are refused."""
    package = plugins_model.get_package_files()
    manifest = _get_manifest(package)
    interface = manifest["extensions"]["com.openai"]["interface"]
    interface["displayName"] = "A name that is much too long for the listing"
    interface["privacyPolicyURL"] = "http://www.jeroenbouma.com/privacy"
    interface["brandColor"] = "#F0F0F0"
    package["plugin.json"] = json.dumps(manifest).encode()
    mcp = json.loads(package["mcp.json"])
    mcp["mcpServers"]["finance-database"]["headers"] = {"Authorization": "x"}
    package["mcp.json"] = json.dumps(mcp).encode()

    problems = " | ".join(plugins_model.validate_package(package))
    assert "displayName" in problems
    assert "privacyPolicyURL" in problems
    assert "brandColor contrast" in problems
    assert "no headers" in problems

    del mcp["mcpServers"]["finance-database"]["extensions"]
    package["mcp.json"] = json.dumps(mcp).encode()
    assert "auth.type must be declared as none" in " | ".join(
        plugins_model.validate_package(package)
    )


def test_the_codex_format_keeps_the_package() -> None:
    """Test that the Codex twin has the same skills and the connection without a type."""
    package = plugins_model.get_package_files()
    codex = plugins_model.convert_to_codex(package)
    assert ".codex-plugin/plugin.json" in codex and "plugin.json" not in codex
    manifest = json.loads(codex[".codex-plugin/plugin.json"])
    assert "$schema" not in manifest and manifest["interface"]["category"] == "Finance"
    server = json.loads(codex[".mcp.json"])["mcpServers"]["finance-database"]
    assert "type" not in server and server["url"].endswith("/mcp")
    assert server["extensions"]["com.openai"]["auth"] == {"type": "none"}
    assert {p for p in codex if p.startswith("skills/")} == {
        p for p in package if p.startswith("skills/")
    }


def test_the_zip_is_written_only_for_a_valid_package(tmp_path: Path) -> None:
    """Test that the controller writes both ZIPs when the package passes."""
    target = tmp_path / "plugin.zip"
    assert plugins_controller.build_plugin(target) == []
    assert plugins_controller.build_plugin(tmp_path / "codex.zip", True) == []
    assert target.stat().st_size > 0


def test_the_claude_plugin_points_at_the_hosted_server() -> None:
    """Test that the Claude plugin and the ChatGPT package connect to the same server."""
    claude = json.loads(
        (ROOT / "plugins/claude/.claude-plugin/plugin.json").read_text()
    )
    chatgpt = json.loads((ROOT / "plugins/chatgpt/mcp.json").read_text())
    url = claude["mcpServers"]["financedatabase"]["url"]
    assert url == chatgpt["mcpServers"]["finance-database"]["url"]
    assert (
        url.startswith(plugins_model.SERVER)
        and (ROOT / "plugins/claude/icon.png").exists()
    )
    skill = (ROOT / "plugins/claude/skills/financial-database/SKILL.md").read_text()
    front = yaml.safe_load(re.match(r"---\n(.*?)\n---", skill, re.S).group(1))
    assert front["name"] == "financial-database" and front["description"]
