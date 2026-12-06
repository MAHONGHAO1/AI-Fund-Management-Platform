"""The AI layer may explain metrics, but it must not become a trading signal."""

from __future__ import annotations

import ai_investment_advisor as advisor


ROW = {
    "基金名称": "测试基金",
    "代码": "000001",
    "近1月收益率": 2.0,
    "近3月收益率": 4.0,
    "近1年收益率": 12.0,
    "近1年基准收益率": 8.0,
    "近1年超额收益率": 4.0,
    "近1年最大回撤": -8.0,
    "近1年年化波动率": 15.0,
    "最大回撤修复天数": 30,
    "近1年夏普比率": 0.8,
    "综合评分(0-10)": 7.2,
    "晨星评级": "四星",
    "当前持有收益率": 5.0,
}


def test_local_fallback_describes_data_without_trade_instructions() -> None:
    short = advisor.mock_short_advice("测试基金", 12.0, -8.0, 5.0)
    detail = advisor.mock_detailed_advice(ROW)
    text = f"{short}\n{detail}"

    assert advisor.advice_respects_boundaries(text)
    assert advisor.advice_numbers_are_consistent(text, ROW)
    assert advisor.AI_DISCLAIMER in advisor.ensure_ai_disclaimer(detail)


def test_all_declared_trade_terms_fall_back() -> None:
    import pytest

    fallback_short = advisor.mock_short_advice("测试基金", 12.0, -8.0, 5.0)
    fallback_detail = advisor.mock_detailed_advice(ROW)
    cases = [f"建议{term}。" for term in advisor.TRADE_INSTRUCTION_TERMS]
    cases += ["建议持有该基金。", "建议将仓位提高到 80%。", "可以考虑赎回一半。"]
    for text in cases:
        short, detail = advisor.validated_advice(
            text, text, ROW, fallback_short, fallback_detail, notify=False
        )
        assert short == fallback_short, text
        assert advisor.AI_DISCLAIMER in detail


def test_benign_boundary_language_is_not_a_trade_instruction() -> None:
    assert advisor.advice_respects_boundaries("本说明不构成买卖指令，也不提供交易方向。")
    assert not advisor.advice_respects_boundaries("建议将仓位提高到 80%。")


def test_ai_text_with_trade_instruction_falls_back() -> None:
    fallback_short = advisor.mock_short_advice("测试基金", 12.0, -8.0, 5.0)
    fallback_detail = advisor.mock_detailed_advice(ROW)
    short, detail = advisor.validated_advice(
        "建议卖出 30% 仓位。",
        "近1年收益率为 12.0%，最大回撤为 -8.0%。建议卖出 30%。",
        ROW,
        fallback_short,
        fallback_detail,
        notify=False,
    )

    assert short == fallback_short
    assert advisor.AI_DISCLAIMER in detail


def test_ai_text_with_metric_mismatch_falls_back() -> None:
    fallback_short = advisor.mock_short_advice("测试基金", 12.0, -8.0, 5.0)
    fallback_detail = advisor.mock_detailed_advice(ROW)
    short, detail = advisor.validated_advice(
        "近1年收益率为 99.0%。",
        "近1年收益率为 99.0%，最大回撤为 -8.0%。",
        ROW,
        fallback_short,
        fallback_detail,
        notify=False,
    )

    assert short == fallback_short
    assert advisor.AI_DISCLAIMER in detail


def test_ai_text_with_consistent_metrics_is_kept_and_disclaimed() -> None:
    short, detail = advisor.validated_advice(
        "近1年收益率为 12.0%。",
        "近1年收益率为 12.0%，最大回撤为 -8.0%。",
        ROW,
        "fallback",
        "fallback detail",
        notify=False,
    )

    assert short == "近1年收益率为 12.0%。"
    assert "近1年收益率为 12.0%" in detail
    assert advisor.AI_DISCLAIMER in detail


def test_oral_metric_phrasing_is_checked() -> None:
    """模型写「近一年赚了 X%」时也要被数值校验拦住，不能只认字段全名。"""
    assert not advisor.advice_numbers_are_consistent("这只基金近一年赚了 99%，回撤很小。", ROW)
    assert advisor.advice_numbers_are_consistent("这只基金近一年赚了 12%，回撤很小。", ROW)


def test_oral_metric_mismatch_falls_back() -> None:
    fallback_short = advisor.mock_short_advice("测试基金", 12.0, -8.0, 5.0)
    fallback_detail = advisor.mock_detailed_advice(ROW)
    short, detail = advisor.validated_advice(
        "近一年赚了 99%。",
        "这只基金近一年赚了 99%，回撤很小。",
        ROW,
        fallback_short,
        fallback_detail,
        notify=False,
    )

    assert short == fallback_short
    assert advisor.AI_DISCLAIMER in detail


def test_negated_trade_terms_are_allowed() -> None:
    """合规句「不建议买入」属于否定语境，不应被当成交易指令。"""
    assert advisor.advice_respects_boundaries("本说明不建议买入或卖出，也不提供目标价。")
    assert advisor.advice_respects_boundaries("以上内容不构成买入、加仓或止盈建议。")


def test_negation_in_one_clause_does_not_cover_the_next() -> None:
    """前一分句的否定不能给后一分句的真实建议打掩护。"""
    assert not advisor.advice_respects_boundaries("不建议观望，建议买入。")
    assert not advisor.advice_respects_boundaries("不构成投资建议；建议将仓位提高到 80%。")


def test_comma_and_blanket_markers_cannot_mask_trade_terms() -> None:
    assert not advisor.advice_respects_boundaries("无需担心回撤，直接买入！")
    assert not advisor.advice_respects_boundaries("本基金没有分红记录，逢低加仓。")
    assert not advisor.advice_respects_boundaries("不建议追高，趁回调建仓！")
    assert not advisor.advice_respects_boundaries("没有业绩雷但可买入。")


def test_nan_metric_rejects_any_hallucinated_percentage() -> None:
    nan_row = {**ROW, "近1年收益率": float("nan"), "近1年最大回撤": float("nan")}
    assert not advisor.advice_numbers_are_consistent("近1年收益率为 12.0%。", nan_row)
    assert not advisor.advice_numbers_are_consistent("近一年赚了 5%。", nan_row)
    assert not advisor.advice_numbers_are_consistent("最大回撤为 8.0%。", nan_row)
    assert advisor.advice_numbers_are_consistent("近1月收益率为 2.0%，近1年收益率暂不可用。", nan_row)


def test_all_mentions_must_match_and_sign_verbs_are_enforced() -> None:
    # 同一指标出现两次时，后一次造数必须拦截
    assert not advisor.advice_numbers_are_consistent(
        "近1年收益率为 12.0%，换个口径说近1年收益率为 99.0%。", ROW
    )
    # 正收益不能说「跌/亏」，负收益不能说「赚/涨」
    assert not advisor.advice_numbers_are_consistent("近一年跌了 12.0%。", ROW)
    loss_row = {**ROW, "近1年收益率": -8.0}
    assert advisor.advice_numbers_are_consistent("近一年跌了 8.0%，最大回撤为 8.0%。", loss_row)
    assert advisor.advice_numbers_are_consistent("近一年亏损 8%，最大回撤 -8.0%。", loss_row)
    assert not advisor.advice_numbers_are_consistent("近一年赚了 8.0%。", loss_row)


def test_both_short_and_detail_required_for_ai_mode_and_secrets_scrubbed(monkeypatch) -> None:
    from types import SimpleNamespace

    class FakeCompletions:
        def __init__(self, content: str):
            self._content = content

        def create(self, **kwargs):
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self._content))])

    # 缺少【详细建议】时必须整段回退并标记 local_fallback
    monkeypatch.setattr(
        advisor,
        "OpenAI",
        lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions("【简短建议】近1年收益率为 12.0%。"))),
    )
    short, detail, mode = advisor.call_qwen_advice_pair(
        ROW, api_key_override="sk-secretkey12345", provider_override="glm", return_status=True
    )
    assert mode == "local_fallback"
    assert short == advisor.mock_short_advice("测试基金", 12.0, -8.0, 5.0)

    # 两段齐全且合规时才标为 ai
    valid_reply = (
        "【简短建议】近1年收益率为 12.0%，回撤可控。\n"
        "【详细建议】近1月收益率为 2.0%，近1年收益率为 12.0%，最大回撤为 8.0%，不构成买入或卖出建议。"
    )
    monkeypatch.setattr(
        advisor,
        "OpenAI",
        lambda **kwargs: SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions(valid_reply))),
    )
    short_ok, detail_ok, mode_ok = advisor.call_qwen_advice_pair(
        ROW, api_key_override="sk-secretkey12345", provider_override="glm", return_status=True
    )
    assert mode_ok == "ai"
    assert "12.0%" in short_ok and advisor.AI_DISCLAIMER in detail_ok

    # 异常日志不得泄露密钥原文
    scrubbed = advisor._scrub_secret("Auth failed for Bearer sk-secretkey12345", "sk-secretkey12345")
    assert "sk-secretkey12345" not in scrubbed
    assert "<已脱敏密钥>" in scrubbed
