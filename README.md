# EECS 6693 · Genus Optimization and AUTO VLSI

## 当前主版本 · AES 综合与物理实现

四臂综合实验锁定 JOINT_GUIDED 的 `trial_0016`。该设计采用 `forward:explorer_normal`、`inverse:nist_low_depth` 和 MHE，映射面积为 2053.08270 `library_area`，较综合基线下降 7.0129098293%，setup WNS / TNS 为 0.1 / 0 ps。 [综合报告](evidence/aes/synthesis/REPORT.md) · [锁定输入](evidence/aes/synthesis/locked_guided_winner/WINNER.json)

单赢家物理上下文 `route_frozen_2118_03` 已完成布线、RC 提取和最终等价证明。1 ns 下 setup WNS 为 −29.996 ps，hold WNS 为 −0.725 ps。封存的流程状态为 `ROUTED`，验证状态为 `INCOMPLETE_EVIDENCE`。 [物理报告](evidence/aes/physical/FINAL_REPORT.md) · [原始封存结果](evidence/aes/physical/final/FINAL_PHYSICAL_RESULT.json)

| 内容 | 入口 |
| --- | --- |
| 综合、搜索、证明实现 | [auto_vlsi](auto_vlsi/) |
| 单赢家物理实现、模板与测试源码 | [auto_vlsi_postlock](auto_vlsi_postlock/) · [validate_winner.py](auto_vlsi_postlock/validate_winner.py) |
| 报告、关键数据、原生收据与复现入口 | [AES 证据索引](evidence/aes/README.md) |

## SHA-256 R9.2 历史阶段

R9.2 在独立 epoch 中研究轮算术和 wrapper 表示，使用当时的课程工具、工艺和完整顶层功能约束。以下状态和执行说明保留该阶段的记录。

- [R9.2 实现概览](R9/README_R9_2.md)、[当前状态](R9/PROJECT_STATE_R9_2.json)
- [R9.2 导航与保存证据复现](R9/docs/README_REPRODUCIBILITY_R9_2.md)
- [本轮执行指南](R9/CODEX_R9_2_EXECUTION_GUIDE_ZH.md)、[RTL 机制](R9/docs/R9_2_RTL_MECHANISMS.md)
- [独立物理路线及主阶段交接](R9/physical_r9_2/EXECUTION.md)

## 历史 R8 结果

本仓库保存已完成的 **R8 单种子三方法试验**：Random、约束 GP-EI 和成本感知 GP-EI/E[T]，以及它所依赖的 R7 baseline、模型修复和功能验证来源。实验使用真实 Columbia Cadence Genus / Conformal 运行结果。

## 报告与结果

- [英文报告（3 页）](R8/reports/output/PROJECT_REPORT_EN.pdf)
- [英文可编辑演示稿（8 页）](R8/reports/output/PROJECT_PRESENTATION_EN.pptx)
- [中文工程报告](R8/REPORT_ZH.md)、[试验明细 CSV](R8/TRIALS.csv)、[成本说明](R8/COSTS_ZH.md)
- [Baseline 说明](docs/BASELINE.md)、[R7 原始报告](baseline/R7/REPORT_ZH.md)、[R7 原始结果表](baseline/R7/FIXED_RESULTS.csv)

三种方法均完成 2 个新控制试验、6 个提案和 1 次独立确认；另有 1 次单独固定 HME 检查，共 **28 次 R8 完整试验**，全部通过完整顶层等价验证。

| 方法 | 搜索试验数 | 确认面积（library_area） | 首次达到本方法最优面积的实际搜索时间（s） | 确认 WNS（ps） |
| --- | ---: | ---: | ---: | ---: |
| Random | 8 | 1304.25390 | 4719.214 | 0（报告值） |
| Constrained GP-EI | 8 | 1304.25390 | 2910.584 | 0（报告值） |
| Constrained GP-EI/E[T] | 8 | 1304.25390 | 2928.579 | 0（报告值） |

![Best feasible area versus actual search-phase elapsed time](docs/figures/best_feasible_area.png)

曲线使用实际累计搜索阶段时间，包含控制试验、选点、传输和解析。虚线只是把最后一次测量的最优值延续至共同的 5400 s 工作预算终点；独立确认成本另列。[图表原始数据](R8/reports/source/final_report_data.json)保留完整精度。

三种方法达到相同的观测最优面积。两种 BO 在本次运行中较早达到该面积；BO 与成本感知 BO 的六个提案顺序完全相同，本轮没有观察到成本加权带来的额外优势。这是 **一个设计、一个种子、固定方法顺序、共享服务器**上的探索性结果，不能推导统计优势或全局最优。

## 完整实现与原始记录

| 路径 | 内容 |
| --- | --- |
| [R8/src/genus_random/](R8/src/genus_random/) | GP、EI、EI/E[T]、结果解析、准入与预算实现 |
| [R8/tools/r8_campaign.py](R8/tools/r8_campaign.py) | 三方法调度、控制试验、提案和唯一胜者确认 |
| [R8/tools/r8_trial.py](R8/tools/r8_trial.py) | 真实 Genus 综合与完整顶层 Conformal 证明适配器 |
| [R8/config/r8_campaign.json](R8/config/r8_campaign.json) | seed 11、36 配置搜索域及固定预算 |
| [R8/flow/](R8/flow/) / [RTL](R8/vendor/tutorial_genus/sources/) / [verification](R8/verification/) | Tcl 流程、RTL、证明输入 |
| [R8/results/](R8/results/) | campaign 记录和逐次试验 JSON |
| [R8/runs/remote/](R8/runs/remote/) | 实际命令、工具日志、网表、SDC、PPA 和证明报告 |
| [R8/control/](R8/control/) | 原始输入绑定、准备记录、阶段记录和实际 keeper 返回 |
| [R8/research/](R8/research/) | 课程资料、补充文献、实现选择与来源说明 |
| [baseline/R7/](baseline/R7/) | 展开的 R7 实现、baseline、原始结果和失败记录 |
| [dependencies/](dependencies/) | 原 R7 checkpoint ZIP 与功能验证父工程来源 |

本仓库导入已完成交付包的内容；R8 与 R7 的原始文件保持原字节，Git 对这些路径关闭换行转换。仓库新增首页、baseline 导航和图表预览。`PACKAGE_README.json` 是原 R8 交付包的元数据；`baseline/` 是 R7 checkpoint 的展开副本。

## 环境与复现

实测环境为 **1 ns 时钟、Genus 21.16-s062_1、Conformal 21.20-s200、ASAP7 7.5-track _28 LVT/TT NLDM**，使用 8 核配置。面积单位为 `library_area`，不是物理面积 μm²；确认 WNS=0 不代表存在正时序余量。

模型 `ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1` 的记录状态为 `qualified_revised`。独立数值 RC 标定和旧模型等效性均未建立，详见 [模型资格记录](baseline/R7/model_candidate/qualification_r7.json)。

重新执行 EDA 需要 Columbia 访问权限、MobaXterm/SSH、Cadence 工具与许可证，以及授权的远端 ASAP7 PDK。PDK payload、工具安装和凭据不属于本交付。原收据保留当时的绝对路径，迁移环境时需明确适配；本仓库不是脱离课程环境即可独立重跑的安装包。

原 R8 owner 已关闭。历史运行入口及预算记录用于说明实际执行，不能通过重跑历史命令重置该 owner。新实验需要新的运行目录、明确的环境路径和独立预算。[R8 README](R8/README.md)及[报告生成说明](R8/reports/source/BUILD_EN.md)提供代码与依赖细节。

精确重放原功能收据还依赖当时外部 Verilator 5.050 二进制和 include 文件；保留的父工程日志不是本次重新执行的功能仿真。R7 原失败、未运行 HME 和原条件 Random C 的状态也保持原样；R8 是后续独立试验，详见 [baseline 说明](docs/BASELINE.md)。
