<!-- Copywriting note: Keep plain human voice and clear early-experiment positioning. -->
# 基金观察 · Fund Lens

**先说清每个数字从哪来，再谈收益；数据撑不起区间就老实写「不可用」，绝不填 `0.00%` 糊弄过去。**

[![tests](https://github.com/MAHONGHAO1/AI-Fund-Management-Platform/actions/workflows/tests.yml/badge.svg)](https://github.com/MAHONGHAO1/AI-Fund-Management-Platform/actions/workflows/tests.yml)
[![release](https://img.shields.io/badge/release-v0.6.2-blue.svg)](https://github.com/MAHONGHAO1/AI-Fund-Management-Platform/releases/tag/v0.6.2)
[![license](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![静态演示](https://img.shields.io/badge/demo-mahonghao1.github.io%2Fdemo-c43c1c.svg)](https://mahonghao1.github.io/demo/)

> **定位说明**：这是我在写具身数据工具 [RoboData](https://github.com/MAHONGHAO1/Embodied-AI-Data-Processing-Platform) 之前做的一个**早期数据溯源练手项目**（`v0.6.2`）。目前作为归档实验保留，不再做大功能扩张。

![v0.6.0 组合总览：虚构合成持仓、冻结公开净值来源、数据日期与右侧检视](docs/screenshots/app_v0.6.0.png)

---

## 一、当年为什么写它？

很多轻量净值工具或脚本有个通病：数据源拉不到就悄悄回退成假数或填个 `0.00%`，历史净值只有 10 天也照样给你算“近一年最大回撤”，或者把大模型随口编的数字直接当分析结论贴到页面上。

这个小工具就是为了验证一套**老实的数据口径**：

- **每一只基金都标清楚数字从哪来**：逐只记录是东方财富实时净值、AkShare 回退、本地冻结快照、模拟净值还是离线演示，连带数据日期和失败原因一并摊开给你看。
- **算不出来就直说「不可用」**：历史长度不够或基准对不上时，界面直接标「不可用」，绝不拿 `0.00%` 凑数。
- **AI 只当可选翻译，不碰核心算账**：所有净值标准化、收益与回撤全由 Python 算死；只有你主动填了 Key，AI 才生成解释文本，且必须过数值一致性与非交易词校验——校验不过就整段退回本地确定性模板（详见 [docs/AI_LAYER.md](docs/AI_LAYER.md)）。

---

## 二、不用装，先点网页看 / 本地 30 秒跑通

- **直接看静态离线演示**：[mahonghao1.github.io/demo/](https://mahonghao1.github.io/demo/)
- **本地跑测试与离线校验**（无需联网、无需真实账户，默认走冻结公开快照 + 虚构合成持仓）：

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

---

## 三、坦诚说边界（什么时候别用它）

- **不连真实券商或基金账户**，默认持仓是虚构合成样例，**不构成任何投资建议**。
- **仅监听本地 `127.0.0.1`**，不是多用户在线理财服务，也没有手机端推送。
- 如果你是来看我目前主力维护的开源工具，建议直接看 [RoboData](https://github.com/MAHONGHAO1/Embodied-AI-Data-Processing-Platform) 和 [agent-shared-workspace](https://github.com/MAHONGHAO1/agent-shared-workspace)。

---

## 相关文档

[证据总表](docs/EVIDENCE.md) · [五分钟复现](docs/REPRODUCTION.md) · [数据源与回退口径](docs/DATA_SOURCES.md) · [AI 层边界](docs/AI_LAYER.md) · [变更记录](CHANGELOG.md) · [MIT 协议](LICENSE)
