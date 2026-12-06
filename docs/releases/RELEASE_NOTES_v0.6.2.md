# v0.6.2 · 审计收口：时区对齐、持仓口径、AI 校验加固与依赖锁定

**纯正确性与工程收口版本，不扩业务范围。** 逐项修复代码与文档审计发现的时区偏移、持仓缩放、边界输入、缓存告警、AI 校验绕过与构建配置问题。

## 核心修复

1. **冻结样本 `Asia/Shanghai (UTC+8)` 日期修正**：`scripts/freeze_nav_fixtures.py` 原以 `timezone.utc` 解析东八区零点毫秒时间戳（`16:00 UTC`），导致 10 只基金冻结样本整体早偏 1 天（周日出现净值、周五缺失）且基金名按 GBK 误解码。现统一改为 `UTC+8` 与 UTF-8 解码，重算全部 10 个基金样本行哈希，与沪深 300 等基准交易日完全对齐，并补充 `window_years` / `capped` 元数据，使「全部」区间不再把成立超 5 年的基金误写成 2021 年起算。
2. **自定义持仓不再被示例快照日静默缩放**：`PUT /api/portfolio` 保存会话持仓时自动关闭 `auto_update_holdings`（恢复示例时重新开启），用户录入金额不再被默认快照日 `2026-05-28` 净值比例改写；同时修复 `update_holding_by_nav` 说明文本漏填快照净值日期的问题。
3. **接口边界与报告防穿透**：`Holding` / `PortfolioUpdate` 启用 `allow_inf_nan=False`、合理有限上下界、1–6 位数字代码校验与重复代码拦截；`analysis_summary` 统一经 `public_value()` 清洗非有限浮点数；Markdown 报告全面改用 `fmt_num` / `fmt_pct` / `fmt_score` 输出「不可用」，彻底杜绝 `"nan"` 字面量；HTML 报告对全部动态文本执行 `html_escape`。
4. **纯 Python 线程安全缓存与健康日志隔离**：用绑定 `(参数, offline_demo_enabled(), fixture_root())` 的线程安全 TTL/LRU 缓存替换 `@st.cache_data`，消除 FastAPI / CLI / `pytest` 下的 Streamlit 缓存告警；`tests/conftest.py` 自动隔离 `FUND_HEALTH_LOG`，且不再把兜底「模拟数据」记为降级数据源。
5. **东方财富实时解析、区间口径与 AI 校验加固**：兼容 `F10DataApi.aspx` 单双引号及空白格式，解析错误不再盲目 `sleep(2)` 重试；历史接口日期统一为 `YYYY-MM-DD`，区间锚点对齐 `<= target_date`，未满所选区间（`truncated=true`）时前端区间收益返回「不可用」，走势图锚定基金与基准首个共同交易日；AI 校验拦截 `NaN` 指标造数、多次引用不一致、口语涨跌方向反写、逗号分句否定穿透与残缺段落，并脱敏异常日志中的密钥与本机路径。
6. **依赖导出与开发容器更新**：由 `uv export --locked --no-dev` 重新生成含 `fastapi` 的 `requirements.txt`，Dependabot 生态切至 `uv`，Dev Container 升级为 Python 3.12 + Node 24 + `fund_web`（端口 `8766`）。

## 验证

| 项 | 结果 |
| --- | --- |
| 代码检查 `ruff check .` | 通过 |
| 后端 `pytest -q` | 75 passed（零 Streamlit 运行时告警） |
| 断网验收 `verify_offline_fixtures.py` | `passed: true`、`funds: 10`、HTTP 请求 0 次 |
| 前端 `npm test` / `npm run build` | 12 passed，生产构建通过 |

## 边界不变

默认持仓仍是虚构合成示例，不连接真实账户、不下单、不构成投资建议。冻结样本是公开数据的带日期快照，非实时行情；外部复现记录仍为 0 条，见 `docs/FEEDBACK.md`。
