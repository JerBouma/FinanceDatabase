"""MCP analytics tests: off by default, counting, storage and the /stats summary."""

import asyncio
import inspect
import json

import pytest

from financedatabase.mcp_server import analytics_model
from financedatabase.mcp_server.analytics_model import UsageAnalytics


def test_analytics_are_off_unless_switched_on(monkeypatch, tmp_path) -> None:
    """Test that a local installation never writes statistics."""
    monkeypatch.delenv(analytics_model.ENABLED_ENVIRONMENT_VARIABLE, raising=False)
    assert (
        analytics_model.create_from_environment("Server", tmp_path / "s.json") is None
    )

    monkeypatch.setenv(analytics_model.ENABLED_ENVIRONMENT_VARIABLE, "1")
    analytics = analytics_model.create_from_environment("Server", tmp_path / "s.json")
    assert analytics is not None
    assert analytics.location == tmp_path / "s.json"


def test_wrapped_tools_are_counted_and_keep_their_signature(tmp_path) -> None:
    """Test that calls and failures are counted and FastMCP still sees the parameters."""
    analytics = UsageAnalytics("Server", tmp_path / "stats.json")

    def lookup(country: str, limit: int = 25) -> str:
        if country == "fail":
            raise ValueError("bad country")
        return country

    wrapped = analytics.wrap_tool("equities", lookup)
    assert list(inspect.signature(wrapped).parameters) == ["country", "limit"]
    assert not hasattr(wrapped, "__wrapped__")

    assert wrapped("Netherlands") == "Netherlands"
    with pytest.raises(ValueError):
        wrapped("fail")

    assert analytics.total_calls == 2
    assert analytics.failed_calls == 1
    assert analytics.calls_per_tool == {"equities": 2}
    assert analytics.failures_per_tool == {"equities": 1}


def test_refused_calls_are_counted_as_invalid_not_failed(tmp_path) -> None:
    """Test that a call refused for its input is flagged but not counted as a failure."""
    analytics = UsageAnalytics("Server", tmp_path / "stats.json")

    def lookup(country: str) -> str:
        raise analytics_model.InvalidInputError(f"Unknown country '{country}'")

    wrapped = analytics.wrap_tool("equities", lookup)
    with pytest.raises(analytics_model.InvalidInputError):
        wrapped("Netherland")

    assert (analytics.total_calls, analytics.failed_calls) == (1, 0)
    assert analytics.invalid_per_tool == {"equities": 1}
    assert analytics.get_summary()["invalid_calls"] == 1


def test_async_tools_are_counted(tmp_path) -> None:
    """Test that coroutine tools are awaited and counted."""
    analytics = UsageAnalytics("Server", tmp_path / "stats.json")

    async def search(query: str) -> str:
        return query

    wrapped = analytics.wrap_tool("search_instruments", search)
    assert asyncio.run(wrapped("Apple")) == "Apple"
    assert analytics.calls_per_tool == {"search_instruments": 1}


def test_counts_survive_a_restart(tmp_path) -> None:
    """Test that saved counts are read back by a new counter."""
    location = tmp_path / "stats.json"
    analytics = UsageAnalytics("Server", location)
    for _ in range(analytics_model.SAVE_EVERY_CALLS):
        analytics.record_call("etfs", seconds=0.5)
    assert json.loads(location.read_text())["total_calls"] == 5

    restarted = UsageAnalytics("Server", location)
    restarted.load()
    assert restarted.total_calls == 5
    assert restarted.calls_per_tool == {"etfs": 5}


def test_summary_reports_totals_without_raw_counts(tmp_path) -> None:
    """Test the totals published at /stats."""
    analytics = UsageAnalytics("Finance Database", tmp_path / "stats.json")
    analytics.record_call("equities", seconds=1.0)
    analytics.record_call("equities", seconds=3.0)
    analytics.record_call("show_options", succeeded=False)

    summary = analytics.get_summary()
    assert summary["server"] == "Finance Database"
    assert summary["total_calls"] == 3
    assert summary["success_rate"] == round(2 / 3, 4)
    assert summary["calls_today"] == 3
    assert len(summary["daily_calls"]) == analytics_model.DAILY_SERIES_DAYS
    assert summary["top_tools"][0] == {
        "tool": "equities",
        "calls": 2,
        "average_seconds": 2.0,
    }


def test_unique_users_are_counted_without_storing_clients(tmp_path) -> None:
    """Test that users are told apart by a keyed hash of address and user agent."""
    analytics = UsageAnalytics("Server", tmp_path / "stats.json", secret=b"secret")
    analytics.record_call("equities", client="1.2.3.4|claude")
    analytics.record_call("etfs", client="1.2.3.4|claude")
    analytics.record_call("equities", client="5.6.7.8|cursor")
    analytics.record_call("equities", client="")

    summary = analytics.get_summary()
    assert summary["unique_users"] == 2
    assert summary["users_today"] == 2
    assert summary["new_users_last_7_days"] == 2
    assert summary["average_calls_per_user"] == 1.5
    assert summary["anonymous_calls"] == 1
    assert summary["daily_calls"][-1]["users"] == 2

    analytics.save()
    stored = (tmp_path / "stats.json").read_text()
    assert "1.2.3.4" not in stored and "claude" not in stored
    other = UsageAnalytics("Server", tmp_path / "stats.json", secret=b"other")
    assert other.get_user("1.2.3.4|claude") != analytics.get_user("1.2.3.4|claude")


def test_client_comes_from_the_forwarded_address() -> None:
    """Test that the visitor's address behind Cloudflare or a proxy is used."""

    class Request:
        def __init__(self, headers):
            self.headers = headers
            self.client = type("Client", (), {"host": "10.0.0.1"})()

    assert analytics_model.get_client(None) == ""
    assert (
        analytics_model.get_client(
            Request({"cf-connecting-ip": "9.9.9.9", "user-agent": "claude"})
        )
        == "9.9.9.9|claude"
    )
    assert (
        analytics_model.get_client(Request({"x-forwarded-for": "8.8.8.8, 10.0.0.2"}))
        == "8.8.8.8|"
    )
    assert analytics_model.get_client(Request({})) == "10.0.0.1|"


def test_secret_is_generated_once(monkeypatch, tmp_path) -> None:
    """Test that a generated secret is kept, so user ids survive a restart."""
    monkeypatch.delenv(analytics_model.SECRET_ENVIRONMENT_VARIABLE, raising=False)
    first = analytics_model.get_secret(tmp_path / "stats.json")
    assert analytics_model.get_secret(tmp_path / "stats.json") == first
    monkeypatch.setenv(analytics_model.SECRET_ENVIRONMENT_VARIABLE, "configured")
    assert analytics_model.get_secret(tmp_path / "stats.json") == b"configured"


def test_stats_route_is_registered(tmp_path) -> None:
    """Test that the summary is served at /stats."""
    from mcp.server.fastmcp import FastMCP
    from starlette.testclient import TestClient

    mcp = FastMCP(name="test")
    analytics = UsageAnalytics("Finance Database", tmp_path / "stats.json")
    analytics.record_call("equities")
    analytics.register_route(mcp)

    response = TestClient(mcp.streamable_http_app()).get("/stats")
    assert response.status_code == 200
    assert response.json()["total_calls"] == 1


def test_browsers_get_a_stats_dashboard(tmp_path) -> None:
    """Test that a browser gets the dashboard at /stats and other clients the JSON."""
    from mcp.server.fastmcp import FastMCP
    from starlette.testclient import TestClient

    mcp = FastMCP(name="test")
    analytics = UsageAnalytics("Finance Database", tmp_path / "stats.json")
    analytics.record_call("equities")
    analytics.register_route(mcp, website="https://example.com/mcp")
    client = TestClient(mcp.streamable_http_app())

    page = client.get("/stats", headers={"Accept": "text/html,*/*;q=0.8"})
    assert page.headers["content-type"].startswith("text/html")
    assert "Most used tools" in page.text and "<code>equities</code>" in page.text
    assert 'href="https://example.com/mcp"' in page.text

    assert client.get("/stats", headers={"Accept": "*/*"}).json()["total_calls"] == 1


def test_calls_are_counted_per_app(tmp_path) -> None:
    """Test that calls are counted per app, and kept and shown on the stats page."""
    analytics = UsageAnalytics("Server", tmp_path / "stats.json")
    analytics.record_call("equities", app="Claude")
    analytics.record_call("etfs", app="Claude")
    analytics.record_call("equities", app="")
    analytics.save()

    restored = UsageAnalytics("Server", tmp_path / "stats.json")
    restored.load()
    assert restored.calls_per_app == {"Claude": 2, "Other": 1}
    summary = restored.get_summary()
    assert summary["calls_per_app"] == [
        {"app": "Claude", "calls": 2},
        {"app": "Other", "calls": 1},
    ]
    assert summary["calls_per_app_since"] == analytics_model.get_today()
    page = analytics_model.render_stats_page(summary, "/stats", "https://example.com")
    assert "Calls per app" in page and "Claude" in page


def test_app_comes_from_the_client_name() -> None:
    """Test that a tool call is counted under the app the client named on connecting."""
    from mcp import types
    from mcp.server.fastmcp import FastMCP
    from mcp.shared.memory import create_connected_server_and_client_session

    mcp = FastMCP(name="test")
    seen = []

    @mcp.tool()
    def which() -> str:
        seen.append(analytics_model.get_client_app())
        return "ok"

    async def call(name: str) -> None:
        async with create_connected_server_and_client_session(
            mcp._mcp_server, client_info=types.Implementation(name=name, version="1")
        ) as client:
            await client.call_tool("which", {})

    for name in ("claude-ai", "cursor-vscode", "my-own-client"):
        asyncio.run(call(name))
    assert seen == ["Claude", "Cursor", "Other"]
    assert analytics_model.get_client_app() == ""
