"""Site Model"""

__docformat__ = "google"

import os
from html import escape
from pathlib import Path
from typing import Any

from starlette.requests import Request
from starlette.responses import HTMLResponse, Response

OPENAI_APPS_CHALLENGE = "FD_MCP_OPENAI_APPS_CHALLENGE"
ICON_DIRECTORY = Path(__file__).parent / "icons"
FULL_ICON = Path(__file__).parent / "mcpb" / "finance_database_icon.png"
ICONS = {
    "/favicon.ico": (ICON_DIRECTORY / "favicon.ico", "image/x-icon"),
    "/favicon-32.png": (ICON_DIRECTORY / "favicon-32.png", "image/png"),
    "/apple-touch-icon.png": (ICON_DIRECTORY / "apple-touch-icon.png", "image/png"),
    "/icon.png": (FULL_ICON, "image/png"),
}
PAGE = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")


def render_setup_page(request: Request, website: str) -> HTMLResponse:
    """
    The setup page for people who open the server in a browser.

    Args:
        request (Request): The request, which gives the server's own URL.
        website (str): The documentation page.

    Returns:
        HTMLResponse: The page.
    """
    return HTMLResponse(
        PAGE.replace("__URL__", escape(f"{request.base_url}mcp")).replace(
            "__WEBSITE__", escape(website)
        )
    )


def check_browser_request(scope: dict) -> bool:
    """
    Whether a request is a browser opening the page: a GET asking for HTML. MCP clients POST
    JSON or GET an event stream, so they never match.

    Args:
        scope (dict): The ASGI scope.

    Returns:
        bool: True for a browser.
    """
    accept = dict(scope.get("headers", [])).get(b"accept", b"").decode().lower()
    return (
        scope.get("method") == "GET"
        and "text/html" in accept
        and "text/event-stream" not in accept
    )


class SetupPageMiddleware:
    """
    Serve the setup page to browsers at the MCP endpoint; everything else passes through.
    """

    def __init__(self, app: Any, website: str, path: str = "/mcp") -> None:
        self.app, self.website, self.path = app, website, path.rstrip("/")

    async def __call__(self, scope: dict, receive: Any, send: Any) -> None:
        if (
            scope["type"] == "http"
            and scope["path"].rstrip("/") == self.path
            and check_browser_request(scope)
        ):
            await render_setup_page(Request(scope, receive), self.website)(
                scope, receive, send
            )
            return
        await self.app(scope, receive, send)


def register_site_routes(mcp: Any, website: str) -> None:
    """
    Serve the icons and the setup page at the root, so browsers and favicon lookups find the
    Finance Database icon.

    Args:
        mcp (Any): The FastMCP server.
        website (str): The documentation page the root page links to.
    """
    if not hasattr(mcp, "custom_route"):
        return

    for path, (file, media_type) in ICONS.items():
        content = file.read_bytes()

        @mcp.custom_route(path, methods=["GET"])
        async def show_icon(
            request: Request,  # noqa: ARG001
            content: bytes = content,
            media_type: str = media_type,
        ) -> Response:
            return Response(
                content,
                media_type=media_type,
                headers={"Cache-Control": "public, max-age=86400"},
            )

    # The token OpenAI shows when a domain is verified for the plugin directory. The route
    # exists only while the variable is set, so a server without it serves nothing there.
    challenge = os.environ.get(OPENAI_APPS_CHALLENGE, "").strip()
    if challenge:

        @mcp.custom_route("/.well-known/openai-apps-challenge", methods=["GET"])
        async def show_challenge(request: Request) -> Response:  # noqa: ARG001
            return Response(challenge, media_type="text/plain")

    @mcp.custom_route("/", methods=["GET"])
    async def show_page(request: Request) -> HTMLResponse:
        return render_setup_page(request, website)
