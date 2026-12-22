import json
import re

from pare_worker_kit import VALID_PRODUCES

from pare_apk_mcp.contract import TOOL_SPECS, WorkerContractAdapter

EXPECTED = {"load", "find_symbol", "grep_smali", "list_methods",
            "extract_dex_strings", "decompile_method", "read_manifest",
            "callers_of", "paths_between", "reachable_sinks"}

def test_all_tools_named():
    assert {s.name for s in TOOL_SPECS} == EXPECTED

def test_adapter_lists_all():
    assert len(WorkerContractAdapter().list_tools()) == len(EXPECTED)


def test_reachability_tools_registered_low():
    from pare_apk_mcp.contract import TOOL_SPECS
    names = {s.name: s for s in TOOL_SPECS}
    for n in ("callers_of", "paths_between", "reachable_sinks"):
        assert n in names, f"{n} missing from TOOL_SPECS"
        assert names[n].risk_tier == "low"


def test_server_wires_reachability_handlers():
    from pare_apk_mcp import tools
    for n in ("callers_of", "paths_between", "reachable_sinks"):
        assert callable(getattr(tools, n))


def test_every_tool_declares_a_produces_value_the_daemon_understands():
    """A typo here is invisible at runtime, which is why it is caught here.

    Dispatch falls back to the safe reading when `produces` is unrecognised,
    so a tool meaning `artifact` and writing `ARTIFACT` would quietly stream a
    file's contents back as a tool result instead of a descriptor. agent_core
    rejects it at build time too; this catches it one repo earlier, where the
    typo actually gets written. The wire test cannot: it compares `_meta`
    against `spec.produces`, so both sides carry the same typo and agree.
    """
    for spec in TOOL_SPECS:
        assert spec.produces in VALID_PRODUCES, (
            f"{spec.name} declares produces={spec.produces!r}, "
            f"which is not one of {VALID_PRODUCES}")


def test_descriptions_use_current_tool_names():
    names = {f"apk_{s.name}" for s in TOOL_SPECS}
    for s in TOOL_SPECS:
        assert "static_" not in s.description, s.name
        assert set(re.findall(r"\bapk_[a-z_]+", s.description)) <= names, s.name


async def test_no_apk_error_names_the_load_tool(monkeypatch):
    from pare_apk_mcp import tools
    from pare_apk_mcp.apk import state
    monkeypatch.setattr(state, "CURRENT", None)
    out = json.loads(await tools.read_manifest())
    assert out["error"] is True
    assert "apk_load" in json.dumps(out)


def test_old_settings_are_ignored(monkeypatch):
    from pare_apk_mcp.config import load_config
    monkeypatch.setenv("PARE_STATIC_JADX_TIMEOUT", "7")
    monkeypatch.delenv("PARE_APK_JADX_TIMEOUT", raising=False)
    assert load_config().jadx_timeout_s == 120
    monkeypatch.setenv("PARE_APK_JADX_TIMEOUT", "9")
    assert load_config().jadx_timeout_s == 9
