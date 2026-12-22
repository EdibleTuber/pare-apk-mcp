import json
from pare_apk_mcp import tools
from tests.fixtures.locate import test_apk, requires_apk, TEST_PACKAGE


@requires_apk
async def test_load_returns_package_and_signals():
    out = json.loads(await tools.load(str(test_apk())))
    assert out.get("error") is not True
    assert out["package"] == TEST_PACKAGE
    assert out["class_count"] >= 1
    assert out["dex_count"] >= 1
    assert "native_libs" in out and "dynamic_load" in out


@requires_apk
async def test_load_replaces_previous():
    await tools.load(str(test_apk()))
    out = json.loads(await tools.load(str(test_apk())))
    assert out.get("error") is not True


async def test_load_rejects_missing_file():
    out = json.loads(await tools.load("/no/such.apk"))
    assert out["error"] is True
