"""Frozen NAV fixtures must be real, dated snapshots, not editable numbers."""

from __future__ import annotations

import json
import shutil

import pytest

import fund_fixtures

CODES = ["006887", "012920", "023895", "008585", "270042",
         "010990", "014881", "009478", "002611", "024642"]
BENCHMARKS = ["沪深300", "科创50", "纳斯达克100", "中证银行", "中证有色金属"]


def test_every_default_fund_has_a_verified_fixture():
    for code in CODES:
        loaded = fund_fixtures.load_nav_fixture(code)
        assert loaded is not None, code
        frame, metadata = loaded
        assert metadata["code"] == code
        assert len(frame) == metadata["row_count"] >= 200
        assert frame["date"].is_monotonic_increasing
        assert (frame["nav"] > 0).all()
        assert metadata["as_of"] == frame["date"].iloc[-1].strftime("%Y-%m-%d")
        assert metadata["source"]["provider"] == "东方财富"
        assert metadata["source"]["response_sha256"]


def test_every_declared_benchmark_has_a_verified_fixture():
    for key in BENCHMARKS:
        loaded = fund_fixtures.load_benchmark_fixture(key)
        assert loaded is not None, key
        frame, metadata = loaded
        assert metadata["key"] == key
        assert len(frame) == metadata["row_count"] >= 200
        assert (frame["nav"] > 0).all()


def test_tampered_fixture_is_rejected(tmp_path, monkeypatch):
    source = fund_fixtures.DEFAULT_FIXTURE_ROOT / "nav" / "006887.json"
    target = tmp_path / "nav" / "006887.json"
    target.parent.mkdir(parents=True)
    shutil.copy2(source, target)
    payload = json.loads(target.read_text(encoding="utf-8"))
    payload["rows"][-1]["nav"] = round(payload["rows"][-1]["nav"] + 0.01, 4)
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("FUND_FIXTURE_DIR", str(tmp_path))
    with pytest.raises(fund_fixtures.FixtureError, match="哈希"):
        fund_fixtures.load_nav_fixture("006887")


def test_unknown_code_is_not_a_fixture():
    loaded = fund_fixtures.load_nav_fixture("999999")
    assert loaded is None


def test_load_nav_fixture_rejects_non_six_digit_or_traversal_codes():
    for bad in ("../benchmarks/hs300", "..\\..\\secret", "6887", "1234567", "abcdef", ""):
        with pytest.raises(fund_fixtures.FixtureError):
            fund_fixtures.load_nav_fixture(bad)


def test_freeze_parse_fund_js_uses_china_timezone_and_marks_capped():
    from datetime import datetime, timezone
    import ai_investment_advisor as advisor
    from scripts import freeze_nav_fixtures as freezer

    assert freezer.FUNDS == {item["code"]: item["name"] for item in advisor.FUNDS}
    # 2026-11-16 00:00:00+08:00 == 2026-11-15 16:00:00Z (Monday in China, Sunday in UTC)
    monday_ms = int(datetime(2026, 11, 15, 16, 0, tzinfo=timezone.utc).timestamp() * 1000)
    old_ms = int(datetime(2019, 1, 2, 16, 0, tzinfo=timezone.utc).timestamp() * 1000)
    js_text = (
        'var fS_name = "诺德新生活混合A";'
        f'var Data_netWorthTrend = [{{"x":{old_ms},"y":1.0}},{{"x":{monday_ms},"y":1.5}}];'
        f'var Data_ACWorthTrend = [[{old_ms},1.0],[{monday_ms},1.6]];'
    )
    ref_now = datetime(2026, 11, 18, 12, 0, tzinfo=timezone.utc)
    name, rows, capped = freezer.parse_fund_js(js_text, "006887", 5, reference_now=ref_now)
    assert name == "诺德新生活混合A"
    assert capped is True
    assert rows == [{"date": "2026-11-16", "nav": 1.5, "acc_nav": 1.6}]


def test_frozen_nav_dates_align_with_hs300_trading_calendar():
    hs300_frame, _ = fund_fixtures.load_benchmark_fixture("沪深300")
    hs300_dates = set(hs300_frame["date"].dt.strftime("%Y-%m-%d"))
    frame, metadata = fund_fixtures.load_nav_fixture("006887")
    fund_dates = set(frame["date"].dt.strftime("%Y-%m-%d"))
    assert metadata["as_of"] == "2026-11-18"
    assert metadata["name"] == "诺德新生活混合A"
    assert metadata["capped"] is True
    # 5 年 1213 个净值日中至少 1205 个与沪深 300 交易日完全重合（仅年末非交易日净值披露例外）
    assert len(fund_dates & hs300_dates) >= 1205
