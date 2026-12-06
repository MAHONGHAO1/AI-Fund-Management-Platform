"""Shared pytest isolation fixtures: keep health logs and caches inside per-test state."""

from __future__ import annotations

import sys

import pytest


@pytest.fixture(autouse=True)
def _isolate_health_log_and_caches(tmp_path, monkeypatch):
    monkeypatch.setenv("FUND_HEALTH_LOG", str(tmp_path / "fund_health.jsonl"))
    for mod_name in ("ai_investment_advisor", "fund_app", "fund_audit"):
        module = sys.modules.get(mod_name)
        if module is not None and hasattr(module, "clear_data_caches"):
            module.clear_data_caches()
    yield
    for mod_name in ("ai_investment_advisor", "fund_app", "fund_audit"):
        module = sys.modules.get(mod_name)
        if module is not None and hasattr(module, "clear_data_caches"):
            module.clear_data_caches()
