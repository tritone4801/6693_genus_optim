# R9.2 成品与交付索引

本页汇总实际已存在的 R9.2 成品和保存证据。**最终课程 PDF、editable PPTX 及版本源码已完成**，root 已逐页查看 3 页 PDF 和 21 页 PPT 的预览。**主综合终态为 `complete_below_target`、`winner_confirmed=true`；物理尝试终态为 `physical_unqualified`。全部 native 工作和费用已关闭，0 unresolved operations。** 源快照 `9d6c2ca0fa46845024834e674f41fb7f3c5a21f8` 已推送至 private 分支并实际回读；独立包、保存证据重放和 ZIP 必要内容回读均已完成。

严格可比范围内，original/MME 的 **minB=1304.25390**，`round_csa_t1`/MMM 的 **maxW=1302.63552 library_area**，确认收益为 **0.001240847353417834（0.1240847353%）**，低于 1% 目标及 3% stretch。这是单个完整 SHA224/SHA256、单 ASAP7 LVT/TT、1 ns 合同下的综合映射单元面积结论，不是功耗测量、布线后闭合、多 corner 或物理签核结论。

[R9.1 private index](PRIVATE_PACKAGE_INDEX.md)、历史 `PROJECT_STATE.json`、`results/epoch2/` 与 `physical/` 保留其原域，不能作为本轮新 baseline、确认、物理结果或交付成功。

## 从这里开始

| 材料 | 实际入口与状态 |
|---|---|
| 最终课程 report | [最终 PDF r3](r9_2_report_package/prepared/final_20261029_r3/R9_2_Final_Course_Report_20261029_r3.pdf)，**3 页、10 pt 正文字号**；[实际 Markdown](r9_2_report_package/prepared/final_20261029_r3/course.md)、[版本源与保存输入](r9_2_report_package/prepared/final_20261029_r3/)、[root 三页视觉检查](r9_2_report_package/validation/final_20261029_r3_pages/root_visual_review.json)。 |
| 最终 PPT 与讲稿 | [最终 PPTX r1](r9_2_presentation_package/output/R9_2_Course_Presentation_final_20261029_r1.pptx)，**21 页，保留可编辑表格与图表**；[完整 notes](r9_2_presentation_package/source/versions/final_20261029_r1/speaker_notes.md)、[版本源码](r9_2_presentation_package/source/versions/final_20261029_r1/)、[全部 slide PNG](r9_2_presentation_package/.build/final_20261029_r1/renders/)、[finalizer 记录](r9_2_presentation_package/.build/final_20261029_r1/validation.json)、[root 21 页视觉检查](r9_2_presentation_package/validation/final_20261029_r1_root_visual_review.json)。未做 Microsoft PowerPoint 应用内渲染检查。 |
| 两页修订 proposal | [PDF](r9_2_proposal_package/R9_2_Revised_Proposal.pdf)、[源稿与生成说明](r9_2_proposal_package/README.md)、[已有生成/视觉检查记录](r9_2_proposal_package/proposal_delivery.json)。这是提案时点的方法文档，不是最终实验报告。 |
| 当前概览与状态 | [README_R9_2](../README_R9_2.md)、[PROJECT_STATE_R9_2](../PROJECT_STATE_R9_2.json)、[本轮决策记录](../DECISIONS_R9_2.md)。 |
| 复现与移植 | [保存证据复现指南](README_REPRODUCIBILITY_R9_2.md)。只重放已有材料与从明确 snapshot 生成文档；不授予新执行时间。 |
| 方法与课程边界 | [R9.2 指导文件](../CODEX_R9_2_EXECUTION_GUIDE_ZH.md)、[本轮授权](../AUTHORIZATION_R9_2.md)、[课程要求](COURSE_REQUIREMENTS.md)。 |
| 主合同、预算与策略 | [冻结主合同](../control/frozen/r9_2_epoch1/contract.json)、[独立预算](../config/r9_2_budget.json)、[搜索策略](../config/r9_2_search_policy.json)。继续保留冻结 producer/输入，不重开已关闭 owner。 |
| 实际完成与费用 | [published completion](../results/r9_2_epoch1/completion.json)、[最终主 owner/费用](../results/r9_2_epoch1/completion_owner.json)、[closed keeper return](../control/owner_r9_2_epoch1/keeper_return.json)。实际 Q2/B5/E16/C4，共27条接纳记录，其中2条为 proof-only Q、25次为完整综合/证明 trial；新鲜3+1确认已完成。 |
| 真实工具退出 | [main_exec_returns](../control/r9_2_development/main_exec_returns.json)、[keeper69077实际回包](../control/r9_2_development/keeper69077_tool_return.json)、[controller18263实际回包](../control/r9_2_development/controller18263_tool_return.json)。两个原工具句柄均实际 exit0。 |
| 原始收据与明确终态快照 | [trial 收据](../results/r9_2_epoch1/trials/)、[lifecycle](../results/r9_2_epoch1/lifecycle.jsonl)、[主关闭 snapshot](../results/r9_2_epoch1/analysis/20261029T204017.310198Z/)：27 accepted、0 pending、0 warnings。最终 PDF/PPT 明确绑定 [post_physical_20261029_r1](../results/r9_2_epoch1/analysis/post_physical_20261029_r1/) 及其 [evidence index](../results/r9_2_epoch1/analysis/post_physical_20261029_r1/evidence_index.json)。 |
| 实际物理终态与成本 | [final_disposition](../physical_r9_2/final_disposition.json) 为 terminal `physical_unqualified`、0 unresolved；[实际 baseline trial](../physical_r9_2/results/trials/physical_r9_2_01_baseline_pilot.json)、[保存物理投影](../results/r9_2_epoch1/analysis/post_physical_20261029_r1/physical_results.json) 与 [失败事实说明](r9_2_report_package/prepared/physical_failure_observations_20261029_r1/observations.md)。一次尝试，native exit1；[keeper13589](../control/r9_2_development/physical_keeper13589_tool_return.json) 与 [controller12918](../control/r9_2_development/physical_controller12918_tool_return.json) 实际 exit0 只表示控制流程终结。 |
| 主→物理交接及流程 | [实际 main_quiescent_handoff](../physical_r9_2/control/main_quiescent_handoff.json)、[独立物理说明](../physical_r9_2/README.md)、[执行边界](../physical_r9_2/EXECUTION.md)、[post-main 命令](../physical_r9_2/POST_MAIN_COMMANDS.md)。已关闭 owner 不可重开；脚本入口不授予重试或新执行时间。 |

## 独立重建的实际本地证据

R9.2 根据 Markdown 指导在新工作树独立重建，未收到指导文件声称的现成 overlay。原包/指南中的本地证据不能直接当成本轮结果。当前实际报告为九个候选各 **23 KAT、9,358 cycles、528 项定向 wrapper 检查**；四个 CSA 候选各 **6,678 组算术样本**。指南历史的 9,124/272 等计数与本轮报告不同，不能混写。有限仿真、软件检查和 native proof/PPA 是不同证据层次。

| 范围 | 已有记录 |
|---|---|
| 完整顶层、算术及编译成功的错误进位负控 | [真实 RTL 回归报告](../evidence/r9_2_local/rtl_regression_final.json)、[机制说明](R9_2_RTL_MECHANISMS.md)。 |
| 严格本地资格消费与 9 × 3 名义动作域 | [资格表](../config/candidate_qualifications_r9_2.json)、[动作目录](../config/action_catalog_r9_2.json)、[消费者记录](../evidence/r9_2_local/qualification_consumer_validation.json)、[搬迁重放记录](../evidence/r9_2_local/qualification_relocation.json)。 |
| 已完成的主软件检查 | [262 项通过记录](../evidence/r9_2_local/software_validation_final.json)；范围为本轮根 tests 与 analysis/tests，不代表全部历史 runtime，也不代表原生实验完成。 |
| 失败与中间版本 | [本地证据目录](../evidence/r9_2_local/)，保留早期失败与后续记录。 |
| 新物理流程的本地准备 | [准备状态与各项局部记录](../physical_r9_2/validation/preparation_status.json)、[Linux Tcl mock 记录](../physical_r9_2/adapter/tests/linux_01/validation.json)。这些均不授予 Innovus 资格。 |

## 主要实现入口

| 用途 | 实际源码 |
|---|---|
| 原始 golden、候选生成与新机制 | [golden](../golden/)、[生成器](../rtl_tools/generate.py)、[R9.2 变换](../rtl_tools/r9_2_transforms.py)。 |
| 资格消费与确定性选点 | [资格消费者](../tools/build_r9_2_catalog.py)、[R9.2 policy](../tools/r9_2_policy.py)、[campaign planner](../tools/r9_campaign.py)。 |
| 当前 profile、执行与正式完成门槛 | [路径/profile](../tools/r9_config.py)、[controller](../tools/r9_run_campaign.py)、[native adapter](../native/adapter.py)、[completion gate](../protocol/completion.py)。 |
| 离线分析与私人包导出 | [分析入口](../analysis/build_results.py)、[R9.2 packager](package_delivery_r9_2.py)。本次导出已完成，实际传输、复制与回读见下方交付记录。 |

## 物理结果与已完成的交付

实际 baseline 匹配 **Innovus 21.16-s078_1**。import 阶段的 `write_sdc -view R9_TT` 返回 SDC-like Tcl 文本，但 helper 没有发现输出文件，报 `Expected exactly one new write_sdc output, found 0`。未验证返回文本的完整性或约束等价。native exit1，未执行 placement、CTS、route、postroute STA 或最终 physical LEC；没有 winner 比较或 retry。trial wall **280.882708297 s** 内含 native wall **198.88765834798687 s**，native CPU 为 **64.254405 s**；独立物理 owner wall **508.46864557266235 s**。这次失败不改变已确认的主综合收益，也不建立物理 PPA 或 signoff。

| 项目 | 当前边界与已有入口 |
|---|---|
| 本地成品与源码 | **已完成**。入口见上表，旧草稿与 dated proposal 保留；最终课程结论来自明确终态 snapshot。 |
| 私有传输 | **源快照已推送并回读**，仓库仍为 private；分支 `work/r9-2-20261029`。源码提交 `9d6c2ca0fa46845024834e674f41fb7f3c5a21f8`，后续只补交付 metadata。 |
| 最终独立包与 ZIP | **已完成并回读**。目录 `D:/Cadence_projects/SHA256_R9_2_PROJECT_20261029_R1`，同级 `.zip`；包内 `PACKAGE_CONTENTS.json` 绑定源码，`PACKAGE_REPLAY.json` 记录 9 个资格候选、27 个动作和主结果的保存证据重放。详见 [交付回执](../control/r9_2_development/delivery_20261029_r1/delivery_record.json)、[ZIP 实际回读](../control/r9_2_development/delivery_20261029_r1/archive_readback.json) 和 [重放副本](../control/r9_2_development/delivery_20261029_r1/package_saved_replay/)。 |

包内 State 是源提交时的交付前检查点，当前分支的 [State](../PROJECT_STATE_R9_2.json) 已补交付状态。`PACKAGE_CONTENTS` 与 ZIP 始终绑定源提交 `9d6c2ca`，不声称包含其后的 metadata 提交；外部 `D:/Cadence_projects/6693_PROJECT/R9_2_DELIVERY_20261029_R1.json` 另记录 metadata 提交及真实远端回读。归档工具终止返回未保留，退出码为 unknown；ZIP 中央目录、必要记录和最终 PDF/PPT 内容已实际读取。未重建 ZIP 或补造 exit0。保存证据重放不等于新原生测量；仍需文档列明的外部运行时、PDK 与许可，未声称 OS 隔离或完全自包含。

`qualified_revised` 的 RC 标定限制、失败与未知结果继续保留。科学结果不构成物理签核、教师批准或课程提交；本轮未代行课程提交或教师沟通。
