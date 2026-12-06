# 基金观察 · Fund Lens

> **个人早期数据溯源练手项目**（2026 年 5 月–11 月）：在把同样思路做成具身数据门禁 [RoboData](https://github.com/MAHONGHAO1/Embodied-AI-Data-Processing-Platform) 之前，先用基金净值场景验证「数据源留痕、区间不足标不可用、回退状态显式展示」。

v0.6.2 · React + TypeScript · FastAPI · Python 3.12 · Node.js 24 · 本地单用户

[![tests](https://github.com/MAHONGHAO1/AI-Fund-Management-Platform/actions/workflows/tests.yml/badge.svg)](https://github.com/MAHONGHAO1/AI-Fund-Management-Platform/actions/workflows/tests.yml) [![release](https://img.shields.io/badge/release-v0.6.2-blue.svg)](https://github.com/MAHONGHAO1/AI-Fund-Management-Platform/releases/tag/v0.6.2) [![license](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE) [![demo](https://img.shields.io/badge/demo-mahonghao1.github.io%2Fdemo-1677ff.svg)](https://mahonghao1.github.io/demo/)

![v0.6.0 组合总览：虚构合成持仓、冻结公开净值来源、数据日期与右侧检视](docs/screenshots/app_v0.6.0.png)

## 核心设计

- **先查来源再看指标**：每只基金分别记录真实净值 / AkShare 回退 / 本地冻结快照 / 模拟净值 / 离线演示五条路径的取数来源、日期与失败原因。
- **不以零值替代缺失**：历史长度不足或无法对齐基准时直接显示「不可用」，不在页面填 `0.00%`。
- **可选 AI 文本层**：Python 负责全部净值标准化、收益与回撤计算；AI 仅在传入密钥且通过数值一致性与非交易词校验后输出解释文本，否则整段回退本地模板。详见 [docs/AI_LAYER.md](docs/AI_LAYER.md)。

## 本地启动与自验

无需联网、无需真实账户（默认以离线冻结净值快照 + 虚构合成持仓运行）：

```powershell
git clone https://github.com/MAHONGHAO1/AI-Fund-Management-Platform.git
cd AI-Fund-Management-Platform
uv sync --locked
uv run --locked python -m pytest -q
uv run --locked python scripts/verify_offline_fixtures.py
```

启动本地工作台（`http://127.0.0.1:8766`）：

```powershell
Push-Location frontend
npm ci
npm run build
Pop-Location
$env:FUND_OFFLINE_DEMO = "true"
uv run --locked python -m fund_web
```

或者直接点开纯静态离线演示：[mahonghao1.github.io/demo/](https://mahonghao1.github.io/demo/)。

## 架构与文档

```mermaid
flowchart LR
  UI[React + TypeScript 工作台] -->|同源 /api| API[FastAPI · 127.0.0.1:8766]
  API --> CORE[Python 分析与来源追踪服务]
  CORE --> DATA[东方财富 / AkShare / 冻结快照 / 模拟数据]
  CORE --> REPORT[Markdown / HTML 报告]
```

- [证据总表](docs/EVIDENCE.md) · [五分钟复现](docs/REPRODUCTION.md) · [数据源与回退口径](docs/DATA_SOURCES.md) · [AI 层边界](docs/AI_LAYER.md) · [变更记录](CHANGELOG.md)

## 边界说明

- 默认持仓为虚构合成样例，离线快照为带日期的公开历史数据；不连接真实交易账户，不构成任何投资建议。
- 仅监听 `127.0.0.1`，无在线多用户服务。
