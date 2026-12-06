# 参与贡献

本项目是个人工程作品，用于展示可追溯、可验证的基金净值来源追踪与组合分析链路。欢迎提 issue 与改进建议；提交 PR 前请先开 issue 讨论。

## 请先读边界

- 本项目**只在本机 `127.0.0.1` 运行**，不提供公网交互实例。
- 默认组合为**虚构合成样例**，不连接真实账户、不执行交易、不提供投资建议；指标不可用时显式显示「不可用」，不以 `0.00%` 代替。
- 离线冻结样本（`fixtures/`）是公开净值页面的带日期快照，不是实时行情；AI 文本层仅作可选指标解释，受数值一致性与非交易词双重校验约束。
- 不接受把合成数据、模拟净值或离线快照包装成实时行情或真实收益证据的改动。

## 本地复现

```bash
# Python：使用项目锁定的环境
uv sync --locked
uv run --locked ruff check .
uv run --locked python -m pytest -q
uv run --locked python scripts/verify_offline_fixtures.py

# 前端
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
```

后端健康检查：`http://127.0.0.1:8766/api/health`。

## 提 issue 时请附

1. 版本号与使用的入口（React 工作台 / Streamlit 旧入口）
2. 可重复的复现步骤
3. 期望行为与实际行为
4. OS、Python / Node / uv 版本、相关日志或截图

## 变更约定

- 保持 API 契约、数据口径与能力边界不变；若必须调整，同步更新 `README.md`、`CHANGELOG.md`、`docs/EVIDENCE.md` 与 `docs/REPRODUCTION.md`。
- 新增截图必须注明数据来源（真实本机服务 / 离线冻结样本 / 合成样例）与拍摄日期。
- 样式改动请沿用 `frontend/src/styles.css` 中已固化的 `--space-*` 与 `--text-*` token。

许可证：MIT，见 [LICENSE](LICENSE)。
