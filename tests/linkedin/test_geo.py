import pytest

from linkedin_mcp_server.linkedin import geo


@pytest.fixture(autouse=True)
def _clear_cache():
    geo._cache.clear()
    yield
    geo._cache.clear()


async def test_numeric_location_passes_through(monkeypatch):
    monkeypatch.setattr(geo, "_lookup", lambda name: pytest.fail("no lookup"))
    assert await geo.resolve_geo_id(" 90009626 ") == "90009626"


async def test_empty_location_is_none():
    assert await geo.resolve_geo_id(None) is None
    assert await geo.resolve_geo_id("  ") is None


async def test_name_is_looked_up_once_and_cached(monkeypatch):
    calls = []

    def fake(name):
        calls.append(name)
        return "115884833"

    monkeypatch.setattr(geo, "_lookup", fake)
    assert await geo.resolve_geo_id("Gurugram") == "115884833"
    assert await geo.resolve_geo_id("gurugram") == "115884833"
    assert calls == ["Gurugram"]


async def test_failed_lookup_returns_none(monkeypatch):
    def boom(name):
        raise OSError("network down")

    monkeypatch.setattr(geo, "_lookup", boom)
    assert await geo.resolve_geo_id("Gurugram") is None
