# 变更记录

## v0.6.2（2026-12-06 发布）· 审计收口：时区对齐、持仓口径、AI 校验加固与依赖锁定

**纯正确性与工程收口版本，不扩业务范围。**

- **冻结样本时区与元数据修正**：修复 `scripts/freeze_nav_fixtures.py` 用 `UTC` 解析东八区零点时间戳导致的 `-1` 天日期偏移及 GBK 名称乱码，对齐 `FUNDS` 默认名称表；重算 `fixtures/nav/*.json` 全部 10 只基金的 `Asia/Shanghai` 交易日与 `rows_sha256`（快照日期 `2026-11-17` 至 `2026-11-18`，与基准日历一致），补充 `capped` / `window_years` 元数据，并限制 `load_nav_fixture` 仅接受 `^\d{6}$` 代码。
- **自定义持仓与快照说明修复**：`fund_service.update_portfolio()` 保存自定义持仓时将 `auto_update_holdings` 设为 `False`（`reset_portfolio()` 恢复 `True`），不再用 `2026-05-28` 快照净值缩放用户录入金额；修复 `update_holding_by_nav` 中 `holding_update_note` 日期为空字符串的问题。
- **接口输入校验与报告防穿透**：`Holding` / `PortfolioUpdate` 增加 `allow_inf_nan=False`、有限数值上下界、`^\d{1,6}$` 代码校验与重复代码拦截；`analysis_summary` 经 `public_value()` 出口过滤非有限值；`build_markdown_report` 全面改用 `fmt_num` / `fmt_pct` / `fmt_score` 输出「不可用」，杜绝 `"nan"` 泄漏；`build_html_report` 对所有动态字段做 `html_escape` 并修正「不可用 / 10」显示。
- **线程安全缓存、东方财富解析与健康日志隔离**：用纯 Python 线程安全 TTL/LRU 缓存替换 `@st.cache_data`（键含 `offline_demo_enabled()` 与 `fixture_root()`），`analyze_fund` 复用缓存净值，消除非 Streamlit 路径下的运行时告警；东方财富 `F10DataApi.aspx` 正则兼容单双引号与空白，确定性解析错误不再 `sleep(2)` 重试；`calc_sharpe` 增加 `std < 1e-12` 护栏；`tests/conftest.py` 自动隔离 `FUND_HEALTH_LOG`，`fund_data.py` 不再把「模拟数据」记为失败数据源。
- **区间收益、走势对齐与 AI 边界加固**：`fund_service.fund_history` 净值与基准日期统一格式化为 `YYYY-MM-DD`，区间起点对齐 `<= target_date`；前端在 `period > 0 && history.truncated` 时区间收益返回「不可用」，`normalizedHistorySeries` 锚定基金与基准首个共同交易日；AI 校验新增 `NaN` 指标防造数、`all(...)` 全量数值核对、口语涨跌正负号与无符号回撤校验、分句标点切分否定、双段落完整性要求、密钥/路径脱敏及前端切基防串台。
- **前端交互、依赖锁定与文档收口**：`api.ts` 将 FastAPI 422 数组 `detail` 格式化为可读中文；持仓编辑器新增按行「删除」按钮；修复 `.fund-alert` 按钮压缩样式，并为 `EChartsCore` 增加 `replaceMerge: ['series']`；`fund_web.py` 动态放行 `FUND_WEB_PORT` 同源端口；重新导出含 `fastapi` 的 `requirements.txt`，更新 `.github/dependabot.yml`（`uv`）、`.devcontainer/devcontainer.json`（Python 3.12 + Node 24 + 端口 `8766`）及复现/证据/贡献文档与 issue 模板。
- **测试**：后端 75 项、前端 12 项通过；断网冻结样本验收通过（HTTP 调用 0 次）。
- 发布说明：[v0.6.2 发布说明](docs/releases/RELEASE_NOTES_v0.6.2.md)

## v0.6.1（2026-11-22 发布）· 默认离线与 AI 边界收口

**两处修复，不加功能。** 解决「界面说的」和「实际做的」对不上的问题。

- **默认离线**：直接 `python -m fund_web` 启动时默认 `FUND_OFFLINE_DEMO=1`，启动日志打印当前数据模式；`/api/analysis` 返回真实 `offline_demo`，界面不再把实时抓取标成「离线演示」。
- **AI 数值校验**：补口语化表述（近一年赚了 X%、近一月跌了 X%、过去一年…），不再只认字段全名。
- **AI 边界校验**：区分否定语境，「不构成买入建议」放行；同一句里否定之后又给出真实建议仍然拦截。
- **净值走势图**：基金净值与比较基准按日期对齐，并各自以区间起点归一化为 100，避免基准点位把基金净值压成贴零直线；新增 `frontend/src/history.test.ts`。
- **证据刷新**：更新组合截图与 `main` 分析截图；新增 `docs/REPRODUCTION.md` 与外部复现 issue 模板；README 首屏改为「30 秒自验」。
- **测试**：后端 61 项、前端 9 项通过。

## v0.6.0（2026-11-18 发布）· 冻结样本与跨领域证据

**把离线演示从合成曲线换成可核对的公开净值快照。**

- **冻结样本**：新增 `fixtures/nav/`（10 只基金 / 9,943 行）与 `fixtures/benchmarks/`（5 个基准 / 6,097 行），共 15 个文件 / 1,124,931 字节；采集脚本 `scripts/freeze_nav_fixtures.py` 记录来源 URL、抓取时间、原始响应哈希和规范行哈希。
- **读取校验**：新增 `fund_fixtures.py`，读取时重算 `rows_sha256`，被改动即失败；样本缺失返回 `None`，不静默修补。
- **离线语义**：新增 `fallback_status = fixture`；`FUND_OFFLINE_DEMO=1` 先读冻结样本，缺失才退回 `synthetic`；基准也走冻结样本，缺失标记 `unavailable`。`load_data` 不再强制把离线基金打成模拟数据。
- **断网验收**：新增 `scripts/verify_offline_fixtures.py`，进程内封死 HTTP，跑完 10 只基金分析、基准比较、历史接口与报告披露检查，HTTP 调用 0 次。
- **AI 边界**：交易指令词从 8 个扩展到 28 个，增加持有 / 仓位 / 赎回模式；测试逐个遍历声明词，边界语句不误伤。
- **浏览器流程**：Playwright 从 1 条增加到 3 条，覆盖冻结样本标识、失败可重试与首页样例标识；前端新增 `fixture` 来源徽标。
- **跨领域文档**：新增 `docs/CROSS_DOMAIN.md`，说明与 RoboData 共用的证据结构与不可外推边界。
- 版本链统一到 0.6.0，并补齐 `docs/releases/RELEASE_NOTES_v0.6.0.md`。
- 发布说明：[v0.6.0 发布说明](docs/releases/RELEASE_NOTES_v0.6.0.md)

## v0.5.0（2026-11-18 发布）· 命名、版本链与 AI 边界收口

**正确性与定位修复版本，无新基金功能。**

- 产品统一为「基金观察 · Fund Lens」；移除 README / FastAPI / 健康检查 / 旧 Streamlit 中的「AI 智选基金助手」和「AI Fund」命名。
- 版本链统一到 0.5.0：README、`pyproject.toml`、`fund_web.py`、`frontend/package.json`、`App.tsx`、发布说明；新增 `tests/test_version_consistency.py`。
- README 测试数量不再自相矛盾：本轮后端 47 项、前端 7 项、浏览器 1 项，统一指向 `docs/EVIDENCE.md`。
- AI 重新定位为可选文字解释层：本地模板不再给交易指令；提示词禁止预测走势和给出买卖比例 / 目标价 / 择时；新增交易指令词与数值一致性两道输出校验，越界即回退。
- 修复模块导入副作用：`bootstrap_streamlit()` 原先在 import 时递归启动 Streamlit 服务并抓取真实净值，导致 pytest 收集挂起；现在只在直接运行时引导。
- 新增 `docs/AI_LAYER.md`、`docs/EVIDENCE.md` 与 `tests/test_fund_ai_layer.py`。
- 发布说明：[v0.5.0 发布说明](docs/releases/RELEASE_NOTES_v0.5.0.md)

## v0.4.0（2026-11-15 发布）

**正确性修复版本，无新功能。** 修掉 4 个会给出错误数值的 P0 口径问题，以及一批 NaN 穿透与可用性缺陷。

- **P0 区间收益口径**：绩效页切换「近 1 月 / 近 3 年」原本只改标题、数值恒为近一年。后端按区间换算回看窗口（最长 3650 天），前端改用所选区间净值首尾计算，并返回「请求天数 / 实际覆盖天数 / 起始日 / 是否截断」。
- **P0 最大回撤漏算窗口外高点**：峰值从「窗口内 max」改为「全历史 cummax」。净值距一年前高点仍低 50% 时不再显示 0.00%。
- **P0 模拟净值推算持仓**：数据源不可用时不再用合成净值改写用户录入的持仓金额与累计收益，保留快照；`analyze_fund` 统一走 `analyze_fund_with_mock` 单一出口。
- **P0 前端自行从模拟净值算收益**：新增契约字段 `synthetic` / `metrics_available`，前端四张 KPI 卡统一门禁，不再由前端比对来源字符串。修复了「最大回撤：不可用」与「区间收益：+21.30%」并排出现的自相矛盾。
- **「全部」区间语义纠正**：`requested_days` 在「全部」时留空，另设 `history_capped` 表达「已取满 10 年回看上限」。此前若用 3650 顶替，所有成立不足 10 年的基金都会误报「数据不完整」。
- **离线演示整体离线**：`fetch_nav_history_with_provenance` 开头短路，不再偷偷发起网络请求。
- **回撤修复天数**：未修复时返回 `NaN` 而非 0，不把「没有天数」伪装成「0 天修好」。
- **池内评分门槛**：四项指标（收益 / 回撤 / 波动 / 夏普）齐全才参与排名，否则整行不可用、不给星级；此前指标缺失会被压成常数 5.0，看着像算过。
- **NaN 不再穿透**：新增 `fmt_score()`，HTML 报告表格、AI 提示词不再印出字面量 `nan`；`public_value()` 增加出口说明。`filter_rows` 不再丢弃不可评分行（离线演示主表原本是空表）。
- **接口失败态**：`/api/funds/{code}`、`/api/export/markdown` 异常统一返回 503，`_safe_error()` 把 Windows / POSIX / UNC 路径脱敏为 `<本机路径>`。
- **净值历史缓存**：`@st.cache_data(ttl=1800)`，按「代码 + 回看窗口 + 刷新令牌」缓存。
- **前端可用性**：历史净值三态与「重新读取」、持仓草稿二次确认、导出报告走 `fetch`+`Blob`、表格行键盘可达（保留 `<tr>` 行语义）、来源徽标新增「未知」灰色态、回退状态中文化、数字输入允许负号、图表 `aria-label` + `sr-only` 摘要、`option` 改 `useMemo` 并去掉 `notMerge`。
- **测试**：后端 34 项通过（新增回撤窗口、评分跳过、覆盖度、合成契约、报告无 nan 等用例）；前端 5 项单测 + 1 项浏览器流程通过。
- **发布说明**：[v0.4.0 发布说明](docs/releases/RELEASE_NOTES_v0.4.0.md)

## v0.3.0（2026-11-12 发布）

- 界面重做为 **16:9 固定工作台**：顶栏 48px、侧栏 216px、主区自适应、检视面板 320px、底部口径状态条 34px；整页不滚动，仅主区与检视面板局部滚动。
- 导航迁入侧栏；新增可收起的右侧检视面板，点击持仓行即在同屏更新绩效、来源与计算说明，不跳页。
- 持仓表改为全宽 32px 行高 + 固定表头；收紧 KPI 与图表高度后，10 行在 1920×1080 首屏全部可见且不被状态条遮挡。
- 收益不可用时以带原因的说明块替代空图，保留「近一年收益」列并显示「不可用」，不以 0.00% 代替。
- 新增两张 1920×1080 真实服务截图（组合总览、绩效与风险），README 增加「v0.3.0 · 16:9 固定工作台」章节与视角索引。
- **纯前端布局层重构**：API 契约、Python 分析逻辑、数据口径、测试范围与「仅本机运行」边界均未改变。

## v0.2.1（2026-11-11 发布）

- README 新增「界面一览」与「为什么单独做这个项目」章节，补齐组合总览加载完成态、数据来源与计算口径页两张真实截图及视角索引表。
- 作品集展示页基金区扩充为三张界面图与折叠的 7 秒演示，明确离线合成演示模式与能力边界。
- 版本与发布说明同步；功能代码、测试范围与数据口径未变。

## v0.2.0

- 将净值与比较基准加载抽为可单独测试的数据层，报告保留实际来源、日期、回退状态与失败原因。
- 模拟净值不再请求或生成比较基准；基准收益和超额收益明确不可用。
- 新增锁定依赖文件与 Python 3.12 GitHub Actions；README 的安装和测试命令与 CI 一致。
- 扩展数据源字段、异常、离线行为和报告来源测试。
- 新增独立风格的 React + TypeScript 基金观察界面及 FastAPI 本地桥接，默认由 `127.0.0.1:8766` 同源托管。
- 增加组合总览、收益风险、来源说明、离线合成展示与浏览器关键流程测试；旧 Streamlit 入口保留。
- 缺失的近一年收益与其他空值在界面显示为不可用，不把 `null` 当作 0.00% 收益；补充前端回归测试与更新后的本地展示截图。
- 将图表桥接改为直接使用 ECharts Core，升级锁定依赖并清除 npm audit 已知漏洞。

## v0.1.0

- 默认组合改为虚构合成数据，应用与导出报告均明确标记。
- 新增可选 `FUND_OFFLINE_DEMO=1` 合成净值演示模式，避免展示时等待外部数据源；默认关闭。
- 修正文档中的仓库地址、入口文件和 Windows / macOS / Linux 安装步骤。
- 新增关键数据校验、计算、评分、离线回退与报告测试。
