"""Local, in-memory portfolio state backed by the existing Python analysis code."""

from __future__ import annotations

import importlib
import math
import os
import threading
from copy import deepcopy
from typing import Any

import numpy as np
import pandas as pd


os.environ.setdefault("STREAMLIT_BOOTSTRAPPED", "1")
advisor = importlib.import_module("ai_investment_advisor")

_LOCK = threading.RLock()
_PORTFOLIO = {
    "holdings": advisor.default_holdings(),
    "synthetic": True,
    "snapshot_date": advisor.default_snapshot_date(),
    "auto_update_holdings": True,
    "refresh_token": 0,
}


def public_value(value: Any):
    """响应体统一出口：把非有限 float / NaN / pd.NA 收敛成 None，前端据此显示「不可用」。

    内部计算仍用 float("nan") 作哨兵（数值列要保持 float dtype 才能排序和喂 plotly），
    但绝不允许 NaN 越过这一层——报告文本、JSON 响应都必须在这里变成 null。
    """
    if isinstance(value, dict):
        return {str(key): public_value(item) for key, item in value.items() if key != "评分回测样本"}
    if isinstance(value, (list, tuple)):
        return [public_value(item) for item in value]
    if isinstance(value, np.ndarray):
        return public_value(value.tolist())
    if isinstance(value, np.generic):
        return public_value(value.item())
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if value is pd.NA or value is pd.NaT:
        return None
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def get_portfolio() -> dict:
    with _LOCK:
        return public_value(deepcopy(_PORTFOLIO))


def offline_demo() -> bool:
    """Expose the real data mode so the UI cannot claim "offline" while fetching."""
    return advisor.offline_demo_enabled()


def update_portfolio(holdings: Any) -> dict:
    normalized = advisor.normalize_holdings(holdings)
    if not normalized:
        raise ValueError("组合至少需要一只基金")
    with _LOCK:
        _PORTFOLIO["holdings"] = normalized
        _PORTFOLIO["synthetic"] = False
        _PORTFOLIO["auto_update_holdings"] = False
        _PORTFOLIO["refresh_token"] += 1
        return get_portfolio()


def reset_portfolio() -> dict:
    with _LOCK:
        _PORTFOLIO["holdings"] = advisor.default_holdings()
        _PORTFOLIO["synthetic"] = True
        _PORTFOLIO["snapshot_date"] = advisor.default_snapshot_date()
        _PORTFOLIO["auto_update_holdings"] = True
        _PORTFOLIO["refresh_token"] += 1
        return get_portfolio()


def refresh_data() -> int:
    with _LOCK:
        _PORTFOLIO["refresh_token"] += 1
        return _PORTFOLIO["refresh_token"]


def analysis_rows() -> list[dict]:
    state = get_portfolio()
    rows = advisor.load_data(
        refresh_token=state["refresh_token"],
        holdings_json=advisor.holdings_to_json(state["holdings"]),
        snapshot_date=state["snapshot_date"],
        auto_update_holdings=state["auto_update_holdings"],
        include_advice=False,
    )
    return public_value(rows)


def analysis_summary(rows: list[dict]) -> dict:
    finite_amounts = [
        value for value in (advisor.to_float(row.get("当前持有金额")) for row in rows)
        if math.isfinite(value)
    ]
    finite_profits = [
        value for value in (advisor.to_float(row.get("累计收益")) for row in rows)
        if math.isfinite(value)
    ]
    scores = [
        value for value in (advisor.to_float(row.get("综合评分(0-10)")) for row in rows)
        if math.isfinite(value)
    ]
    sources: dict[str, int] = {}
    for row in rows:
        source = str(row.get("数据来源") or "未知")
        sources[source] = sources.get(source, 0) + 1
    return public_value({
        "fund_count": len(rows),
        "total_amount": round(sum(finite_amounts), 2),
        "total_profit": round(sum(finite_profits), 2),
        "average_score": round(sum(scores) / len(scores), 2) if scores else None,
        "source_counts": sources,
        "as_of": max((str(row.get("最新净值日期") or "") for row in rows), default="") or None,
    })


def _series_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    if frame.empty:
        return []
    formatted = frame[["date", "nav"]].copy()
    formatted["date"] = pd.to_datetime(formatted["date"]).dt.strftime("%Y-%m-%d")
    return formatted.to_dict(orient="records")


def fund_history(code: str, days: int = 365) -> dict:
    code = advisor.normalize_fund_code(code)
    state = get_portfolio()
    row = next((item for item in analysis_rows() if item["代码"] == code), None)
    if row is None:
        raise KeyError("当前组合中没有该基金")
    # 回看窗口跟着请求区间走：否则「近 3 年 / 全部」只能拿到 460 天数据却被当成完整区间。
    lookback = 3650 if days <= 0 else max(460, min(int(days) + 45, 3650))
    nav, nav_source = advisor.load_nav_history_cached(code, lookback, state["refresh_token"])
    if nav.empty:
        raise KeyError("该基金没有可用的净值记录")
    available_start = nav["date"].min()
    available_end = nav["date"].max()
    available_days = int((available_end - available_start).days)
    # 「全部」没有「请求区间」这个概念，requested_days 必须留空；
    # 用 3650 顶上去会让所有成立不足 10 年的基金都误报「数据不完整」。
    requested_days = int(days) if days > 0 else None

    benchmark = pd.DataFrame(columns=["date", "nav"])
    benchmark_source = row.get("基准来源信息", {})
    if nav_source.source != "模拟数据":
        fund_type = advisor.classify_fund(row["基金名称"])
        benchmark_key = advisor.benchmark_for_fund(row["基金名称"], fund_type)
        benchmark, benchmark_provenance = advisor.load_benchmark_history(
            benchmark_key, state["refresh_token"], lookback
        )
        benchmark_source = benchmark_provenance.as_dict()

    truncated = False
    if days > 0:
        target_date = available_end - pd.Timedelta(days=days)
        base_candidates = nav.loc[nav["date"] <= target_date]
        truncated = base_candidates.empty
        if not base_candidates.empty:
            anchor_date = base_candidates.iloc[-1]["date"]
            nav = nav.loc[nav["date"] >= anchor_date]
        else:
            nav = nav.loc[nav["date"] >= target_date]

    if not benchmark.empty and not nav.empty:
        benchmark = benchmark.loc[benchmark["date"] >= nav["date"].iloc[0]]

    source_capped = bool(getattr(nav_source, "capped", False))
    source_lookback = getattr(nav_source, "lookback_days", None)
    effective_lookback = min(lookback, int(source_lookback)) if source_lookback else lookback
    if nav_source.fallback_status == "fixture":
        history_capped = bool(days <= 0 and source_capped)
    else:
        history_capped = bool(days <= 0 and (source_capped or available_days + 10 >= effective_lookback))

    return public_value({
        "code": code,
        "fund_name": row["基金名称"],
        "nav": _series_records(nav),
        "benchmark": _series_records(benchmark),
        "nav_provenance": nav_source.as_dict(),
        "benchmark_provenance": benchmark_source,
        "benchmark_available": not benchmark.empty and bool(benchmark_source.get("available", True)),
        # 区间覆盖度：前端据此说明「请求 3 年但数据源只有 N 天」，不把截断当成完整区间。
        "requested_days": requested_days,
        "available_days": available_days,
        "coverage_start": available_start.strftime("%Y-%m-%d"),
        "coverage_end": available_end.strftime("%Y-%m-%d"),
        "truncated": truncated,
        # 「全部」页的另一种不确定性：数据正好顶满回看上限（如 10 年或 5 年冻结窗口），更早记录可能没取到。
        # 这与「基金成立时间短」是两件事，必须分开表达，不能混成一个 truncated。
        "history_capped": history_capped,
        "lookback_days": effective_lookback if (days <= 0 and source_capped) else lookback,
        # 指标可用性由后端裁决：前端不再自行比对来源字符串，避免两端口径漂移。
        "synthetic": nav_source.source == "模拟数据",
        "metrics_available": nav_source.source != "模拟数据" and row.get("指标可用") is not False,
    })


def advice(code: str, api_key: str, provider: str) -> dict:
    code = advisor.normalize_fund_code(code)
    row = next((item for item in analysis_rows() if item["代码"] == code), None)
    if row is None:
        raise KeyError("当前组合中没有该基金")
    short, detail, mode = advisor.call_qwen_advice_pair(
        row,
        api_key_override=api_key,
        provider_override=provider,
        return_status=True,
    )
    return {"code": code, "short": short, "detail": detail,
            "mode": mode, "disclaimer": advisor.COMPLIANCE_DISCLOSURE}
