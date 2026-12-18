"""Plugins Controller"""

__docformat__ = "google"

import argparse
import sys
from pathlib import Path

from scripts.plugins import plugins_model


def build_plugin(output: Path, codex_format: bool = False) -> list[str]:
    """
    Write the ChatGPT plugin ZIP when the package passes the submission rules.

    Args:
        output (Path): The ZIP to write.
        codex_format (bool): Write the Codex format, the fallback when the portable format is
            refused. Defaults to False.

    Returns:
        list[str]: The problems found, empty when the ZIP is written.
    """
    package = plugins_model.get_package_files()
    problems = plugins_model.validate_package(package)
    if problems:
        return problems
    plugins_model.write_package(
        plugins_model.convert_to_codex(package) if codex_format else package, output
    )
    return []


def main() -> None:
    """
    Build the ChatGPT plugin ZIP and its Codex-format twin from the command line.
    """
    parser = argparse.ArgumentParser(
        description="Build the ZIP that is uploaded to ChatGPT's plugin directory."
    )
    parser.add_argument("output", nargs="?", default="finance-database-plugin.zip")
    target = Path(parser.parse_args().output)
    twin = target.with_name(f"{target.stem}-codex-format.zip")
    problems = build_plugin(target) + build_plugin(twin, codex_format=True)
    for problem in problems:
        print("PROBLEM:", problem)
    print("not written" if problems else f"{target} and {twin} written")
    sys.exit(1 if problems else 0)
