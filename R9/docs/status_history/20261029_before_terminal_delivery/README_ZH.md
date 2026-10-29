# AUTO_VLSI R9：受验证约束的 RTL 与综合流程协同优化

2026-10-28。目标：在完整 SHA224/SHA256 行为、1 ns 时序要求、课程 Cadence 工具链与 ASAP7 工艺保持一致的条件下，相对较强静态基线争取 1% 面积改善，3% 为伸展目标。

## 当前交付状态

本包已实现候选 RTL 生成、明确的 golden/candidate 绑定、离线候选选择和结果证据校验，并完成本地软件与 Icarus 功能回归。**本轮没有运行 Genus、Conformal 或 Innovus；1%–3% 尚未测得。** 当前环境无法读取 GitHub 仓库（404），也没有现有 cadpc SSH 配置，因此这是基于已核验归档制作的独立 R9 增量包，尚未写入远端仓库或接入可运行的 native adapter。

主入口是 [项目重构规格](docs/PROJECT_CHARTER_ZH.md) 与 [原生流程接入说明](docs/NATIVE_INTEGRATION_ZH.md)。[相关研究](docs/RELATED_WORK.md) 和 `references.json` 解释借鉴了哪些方法以及证据的适用边界。

## 内容

| 路径 | 用途 |
|---|---|
| `config/campaign_plan.json` | 新目标、功能边界、baseline 和候选顺序 |
| `config/budget_plan.json` | 8 小时综合/LEC 上限、27 次完整 trial 上限及后续条件预算 |
| `config/action_catalog.json` | 16 个同状态 RTL 组合 × 3 个 recipe，共 48 个可描述动作 |
| `config/candidates/` | 10 个首轮候选、original 和两个可选队列候选 |
| `rtl_tools/generate.py` | 从固定原始源生成变体，保存 hash 与 golden/candidate 角色 |
| `golden/`、`rtl_tools/golden/` | 两份相同的四文件 BSD 许可原 RTL；后者供工具独立运行 |
| `tools/select_next.py` | Random 与消融后局部搜索的纯选点函数，无 EDA 启动能力 |
| `protocol/` | 对已经独立审计的结果进行身份、可行性、成本和保守收益检查 |
| `tests/` | 软件负向测试、完整顶层差分仿真和已知答案测试 |
| `validation/` | 本轮实际本地检查结果；不包含新的 native PPA 或形式验证结果 |

## 本地使用

从本目录执行：

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 rtl_tools/generate.py --source-dir golden --spec config/candidates/all_same_state.json --output-dir work/all_same_state
python3 tools/build_catalog.py --output work/action_catalog.json
```

完整 RTL 回归需要 Icarus Verilog，执行 `python3 tests/run_rtl_regression.py --help` 查看可配置的二进制路径。本轮采用单独解包到工作目录的 Icarus 12.0；这只是快速功能检查，正式综合与等价证明仍采用课程 Cadence 工具。

`protocol/` 的演示数据仅用于软件测试，明确标记为 synthetic；不能合入任何工程结果表。离线选点需要已经审计的历史记录；本包不把查表耗时当作 EDA 实际运行时间。

## 接入现有项目

在可访问的最新 checkout 中建立独立 `R9/` 并放入本包。先核对本包 `config/source_provenance.json`、当前 Git HEAD 和用户未提交工作；不要覆盖 R7/R8 或按旧 owner 重新运行。按 `docs/NATIVE_INTEGRATION_ZH.md` 连接现有资源、预算与原生日志校验底座，再启动新的有界 campaign。

原始课程要求的工具链/工艺保持不变。旧提案中的固定 RTL、仅三 effort、三种 BO 比较由本轮用户授权改为新的研究范围；课程题目修订稿尚未向教师发送或获得教师确认。
