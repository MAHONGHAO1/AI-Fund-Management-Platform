"""Loopback-only local API and frontend host for Fund Lens."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

import fund_service


ROOT = Path(__file__).resolve().parent
FRONTEND_DIST = ROOT / "frontend" / "dist"


def _allowed_origins() -> set[str]:
    origins = {
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:4173", "http://127.0.0.1:4173",
        "http://localhost:8766", "http://127.0.0.1:8766",
    }
    port = os.getenv("FUND_WEB_PORT", "8766").strip()
    if port.isdigit() and 1 <= int(port) <= 65535:
        origins.add(f"http://localhost:{port}")
        origins.add(f"http://127.0.0.1:{port}")
    return origins


ALLOWED_ORIGINS = _allowed_origins()


class Holding(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    code: str = Field(min_length=1, max_length=16)
    name: str = Field(min_length=1, max_length=100)
    amount: float = Field(ge=0, le=1e12)
    hold_ret: float = Field(default=0, ge=-100, le=1e6)
    cum_profit: float = Field(default=0, ge=-1e12, le=1e12)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        cleaned = value.strip()
        if not re.fullmatch(r"\d{1,6}", cleaned):
            raise ValueError("基金代码须为 1 至 6 位数字")
        return cleaned.zfill(6)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("基金名称不能为空")
        return cleaned


class PortfolioUpdate(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    holdings: list[Holding] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def reject_duplicate_codes(self) -> "PortfolioUpdate":
        seen: set[str] = set()
        duplicates: list[str] = []
        for item in self.holdings:
            if item.code in seen and item.code not in duplicates:
                duplicates.append(item.code)
            seen.add(item.code)
        if duplicates:
            raise ValueError(f"存在重复的基金代码：{'、'.join(duplicates)}")
        return self


class AdviceRequest(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    api_key: str = Field(default="", max_length=500)
    provider: Literal["glm", "dashscope"] = "glm"


_PATH_PATTERNS = (
    re.compile(r"[A-Za-z]:[\\/][^\s'\"、，。）)]+"),
    re.compile(
        r"/(?:Users|home|opt|data|var|private|tmp|etc|root|srv|mnt|proc|usr|app|workspaces?)/[^\s'\"、，。）)]+"
    ),
    re.compile(r"\\\\[^\s'\"、，。）)]+"),
)
_SECRET_PATTERNS = (
    re.compile(r"(?i)bearer\s+[^\s'\"、，。）)]+"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{6,}\b"),
    re.compile(r"(?i)(?:api[_-]?key|token|secret)\s*[:=]\s*[^\s'\"、，。）)]+"),
)


def _safe_error(exc: Exception, label: str, *, secret: str = "") -> str:
    """错误信息对外只保留类型与原因，本机绝对路径与密钥一律脱敏。"""
    text = f"{type(exc).__name__}: {exc}"
    clean_secret = secret.strip()
    if len(clean_secret) >= 4:
        text = text.replace(clean_secret, "<已脱敏密钥>")
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub("<已脱敏密钥>", text)
    for pattern in _PATH_PATTERNS:
        text = pattern.sub("<本机路径>", text)
    if len(text) > 240:
        text = text[:240] + "…"
    return f"{label}：{text}"


def create_app() -> FastAPI:
    allowed_origins = _allowed_origins()
    app = FastAPI(title="Fund Lens local workbench", version="0.6.2", docs_url=None, redoc_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

    @app.middleware("http")
    async def reject_nonlocal_origins(request, call_next):
        origin = request.headers.get("origin")
        if origin and origin not in allowed_origins:
            return JSONResponse({"detail": "仅允许本机工作台来源访问"}, status_code=403)
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(allowed_origins),
        allow_methods=["GET", "POST", "PUT"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    def health():
        return {"status": "ok", "app": "基金观察 · Fund Lens", "version": "0.6.2", "scope": "loopback"}

    @app.get("/api/data-sources")
    def data_sources():
        """跨次的数据源健康表；判定口径见 docs/DATA_SOURCES.md。"""
        from fund_health import load_entries, summarize
        entries = load_entries()
        return {"sources": summarize(entries), "record_count": len(entries),
                "note": "连续失败达到 2 次标为 degraded；模拟数据不是真实来源，只作兜底。"}

    @app.get("/api/portfolio")
    def portfolio():
        return fund_service.get_portfolio()

    @app.put("/api/portfolio")
    def update_portfolio(request: PortfolioUpdate):
        try:
            return fund_service.update_portfolio([holding.model_dump() for holding in request.holdings])
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @app.post("/api/portfolio/reset")
    def reset_portfolio():
        return fund_service.reset_portfolio()

    @app.post("/api/data/refresh")
    def refresh_data():
        return {"refresh_token": fund_service.refresh_data()}

    @app.get("/api/analysis")
    def analysis():
        try:
            rows = fund_service.analysis_rows()
            return fund_service.public_value({
                "rows": rows,
                "summary": fund_service.analysis_summary(rows),
                "offline_demo": fund_service.offline_demo(),
            })
        except Exception as exc:
            raise HTTPException(status_code=503, detail=_safe_error(exc, "数据分析暂不可用")) from exc

    @app.get("/api/funds/{code}")
    def fund_detail(code: str):
        try:
            normalized = fund_service.advisor.normalize_fund_code(code)
            row = next((item for item in fund_service.analysis_rows() if item["代码"] == normalized), None)
            if row is None:
                raise KeyError("当前组合中没有该基金")
            return row
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail=_safe_error(exc, "基金详情暂不可用")) from exc

    @app.get("/api/funds/{code}/history")
    def fund_history(code: str, days: int = 365):
        if days not in {30, 90, 365, 1095, 0}:
            raise HTTPException(status_code=422, detail="days 仅支持 30、90、365、1095 或 0（全部）")
        try:
            return fund_service.fund_history(code, days)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=503, detail=_safe_error(exc, "净值历史暂不可用")) from exc

    @app.post("/api/funds/{code}/advice")
    def advice(code: str, request: AdviceRequest):
        try:
            # The API key is used for this request only; it is never stored or logged.
            return fund_service.advice(code, request.api_key, request.provider)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=503, detail=_safe_error(exc, "建议生成暂不可用", secret=request.api_key)
            ) from exc

    @app.get("/api/export/markdown")
    def export_markdown():
        try:
            rows = fund_service.analysis_rows()
            state = fund_service.get_portfolio()
            report = fund_service.advisor.build_markdown_report(rows, synthetic_portfolio=state["synthetic"])
        except Exception as exc:
            raise HTTPException(status_code=503, detail=_safe_error(exc, "报告导出暂不可用")) from exc
        return Response(report, media_type="text/markdown; charset=utf-8",
                        headers={"Content-Disposition": "attachment; filename=fund-analysis.md"})

    if FRONTEND_DIST.is_dir() and (FRONTEND_DIST / "index.html").is_file():
        app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    # README promises offline demo data by default; direct startup used to fetch the
    # network silently while the UI still said "offline". Default to the frozen
    # snapshot and let callers opt into live sources with FUND_OFFLINE_DEMO=0.
    os.environ.setdefault("FUND_OFFLINE_DEMO", "1")
    mode = "离线冻结样本" if fund_service.offline_demo() else "实时数据源"
    print(f"Fund Lens · 数据模式：{mode}（FUND_OFFLINE_DEMO={os.environ.get('FUND_OFFLINE_DEMO')}）")
    uvicorn.run("fund_web:app", host="127.0.0.1", port=int(os.getenv("FUND_WEB_PORT", "8766")), reload=False)
