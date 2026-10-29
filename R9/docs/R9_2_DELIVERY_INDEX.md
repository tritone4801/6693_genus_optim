# R9.2 交付准备索引

本页只汇总已存在的 R9.2 材料及未完成项。**主实验仍活动，最终确认、物理结果和最终交付尚未完成**；实际进展以 [当前 State](../PROJECT_STATE_R9_2.json) 和真实收据为准，不从筛选最小面积推断确认收益。

[R9.1 private index](PRIVATE_PACKAGE_INDEX.md)、历史 `PROJECT_STATE.json`、`results/epoch2/` 与 `physical/` 保留其原域，不能作为本轮新 baseline、确认、物理结果或交付成功。

## 从这里开始

| 材料 | 实际入口与状态 |
|---|---|
| 两页修订 proposal | [PDF](r9_2_proposal_package/R9_2_Revised_Proposal.pdf)、[源稿与生成说明](r9_2_proposal_package/README.md)、[已有生成/视觉检查记录](r9_2_proposal_package/proposal_delivery.json)。这是提案时点的方法文档，不是最终实验报告。 |
| 当前概览与状态 | [README_R9_2](../README_R9_2.md)、[PROJECT_STATE_R9_2](../PROJECT_STATE_R9_2.json)、[本轮决策记录](../DECISIONS_R9_2.md)。 |
| 复现与移植 | [保存证据复现指南](README_REPRODUCIBILITY_R9_2.md)。只重放已有材料与从明确 snapshot 生成文档；不授予新执行时间。 |
| 方法与课程边界 | [R9.2 指导文件](../CODEX_R9_2_EXECUTION_GUIDE_ZH.md)、[本轮授权](../AUTHORIZATION_R9_2.md)、[课程要求](COURSE_REQUIREMENTS.md)。 |
| 主合同、预算与策略 | [冻结主合同](../control/frozen/r9_2_epoch1/contract.json)、[独立预算](../config/r9_2_budget.json)、[搜索策略](../config/r9_2_search_policy.json)。主阶段活动时不改 producer 或绑定输入。 |
| 实际主记录 | [当前 owner](../control/owner_r9_2_epoch1/)、[trial 收据](../results/r9_2_epoch1/trials/)、[lifecycle](../results/r9_2_epoch1/lifecycle.jsonl)、[已保存分析版本](../results/r9_2_epoch1/analysis/)。活动 snapshot 不是终态决定。 |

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
| 离线分析与私人包导出 | [分析入口](../analysis/build_results.py)、[R9.2 packager](package_delivery_r9_2.py)。源码入口存在不表示它们已经完成最终导出。 |

## 尚未完成的最终交付

| 项目 | 当前边界与已有入口 |
|---|---|
| 最终课程 report | **未完成**。已有 [报告说明/生成入口](r9_2_report_package/README.md) 和 [pilot5 时点 PDF 草稿](r9_2_report_package/prepared/20261029T181602Z_course_pilot5_draft_r1/course_report_draft_r1.pdf)；草稿不替代真实终态报告。 |
| 最终 PPT 与讲稿 | **未完成**。已有 [展示构建说明](r9_2_presentation_package/README.md) 和 [interim_pilot5 PPTX](r9_2_presentation_package/output/R9_2_Course_Presentation_interim_pilot5_r1.pptx)；中期版本不是 final。 |
| 新物理执行与实际 disposition | **未完成、未取得原生资格**。已有 [独立物理目录说明](../physical_r9_2/README.md)、[执行边界](../physical_r9_2/EXECUTION.md) 和 [post-main 具体命令](../physical_r9_2/POST_MAIN_COMMANDS.md)。必须先取得主 keeper/controller 真实终态及合法交接；当前不执行这些准备/原生命令。 |
| 最终独立包与压缩包 | **未完成**。现有入口为 [R9.2 packager](package_delivery_r9_2.py) 与 [终态后导出说明](README_REPRODUCIBILITY_R9_2.md)。本页不虚构包路径、不声明已导出或已推送。 |

最终报告、PPT、物理结论和私人包只能在实际终态与费用闭合后更新此页。`qualified_revised` 的 RC 标定限制、所有失败/未知/部分结果继续保留；文档或压缩成功不等于科学完成、物理签核、教师批准或课程提交。
