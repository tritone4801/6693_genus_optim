# SHA256 ASAP7 R8 三方法试验工程

先读 `REPORT_ZH.md`、`COSTS_ZH.md` 和 `TRIALS.csv`。英文交付位于 `reports/output/PROJECT_REPORT_EN.pdf` 与 `PROJECT_PRESENTATION_EN.pptx`（仅在实际生成后存在）。`reports/delivery_summary.json` 是报告快照，真正的 campaign 记录在 `results/r8_campaign/summary.json` 与 `events.jsonl`，逐项原始结果在 `results/trials/`，工具输出在 `runs/remote/`。

## 代码与数据

- `tools/r8_campaign.py`：三方法调度、预算准入与唯一胜者确认；`config/r8_campaign.json`：固定 seed 11、36 配置和预算。
- `src/genus_random/r8_bo.py`：纯 Python 固定核 GP、EI 和 EI/E[T]。
- `tools/r8_trial.py`：真实综合+LEC 试验适配；`flow/`、`vendor/tutorial_genus/sources/`、`verification/`：流程、RTL 与证明输入。
- `control/owner_r8/`：原始阶段和准入记录；`control/trial_preparation/`：输入及资格依赖；`research/`：补全资料及方法依据。
- `tools/r8_finalize.py`：只读取结果生成本交付。默认不打包；`--package NEW.zip` 显式创建新归档，拒绝覆盖。`--package-only` 只打包已有快照，`--deadline-utc` 可传入原预留尾段的绝对截止时间。`--owner` 指现有 owner，脚本不会修改它。

## 运行与复现边界

本工程是可检查的实际代码和证据交付，**不是跨机器完全独立、无需环境配置即可重跑的包**。真实 EDA 依赖 Columbia VPN/MobaXterm SSH 入口、当前授权 host/user、Cadence Genus 21.16 与 Conformal 21.20、相应许可证、课程远程环境和授权 ASAP7 PDK。PDK、许可证与工具安装没有复制到工程包；`.lib.gz` 的远程显式来源及生成关系保留在输入记录中。

工程的冻结资格、baseline、proposal 与验证器依赖 R7。归档显式携带原始 `dependencies/SHA256_ASAP7_MODEL_R7_CHECKPOINT_20261026.zip`。展开后的 `R7/` 是历史证据，不可覆盖或重开其 owner。原功能试验父工程 `GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1` 的 experiment.lock.json、正负 receipt、functional_001 输入/日志、测试平台、原功能解析器、四份 RTL、NIST 向量归档及 secworks 九块测试来源，以 `dependencies/functional_parent/` 保存（若源缺失会明确记录）。收据中保留原绝对路径；移机需要显式路径适配和重新建立当时外部依赖，不可仅改文本就声称原证据仍可直接执行。

精确重放原功能收据还会读取 `6693_PROJECT_R2_20261022/runs/dependencies/verilator-5.050` 下绑定的 Verilator 5.050 二进制及 include 文件；这些外部工具安装没有随包复制。原功能仿真的已编译测试二进制、执行记录和正负日志仍保留在 functional_001 中，不能把保留日志误称为本轮重新运行该测试。

在原工作区可运行 `python tools/r8_campaign.py --describe` 查看冻结参数；实际 `--run` 仅适用于已经声明、准入和连接的现有 R8 owner。历史 owner 关闭后不能通过重跑命令恢复或重置预算。默认报告命令：`python tools/r8_finalize.py`。该命令不调用 Cadence、不重新判定模型资格、不写审计或额外校验清单。

新 R8 是单 seed 探索性 pilot；原条件 C、多 seed 统计优势、独立 RC 标定、物理/硅签核均未声称完成。未知或未运行内容保持原状。
