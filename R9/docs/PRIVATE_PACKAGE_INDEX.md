# R9.1 最终私有交付索引

最终科学快照为 **2026-10-29 00:11:43 UTC**。主实验已关闭，状态 `complete_below_target`；确认收益 **0.0525404%**，未达 1% 目标。物理 owner 已关闭，baseline pilot 导入失败，状态 `physical_unqualified`；winner/repeat 未运行，H4 未评估。研究结论与文件交付成功分开记录。

私有提交、推送和独立包的实际进度以同目录 `PRIVATE_PACKAGE_INDEX.json`、`../DELIVERY_STATUS.json` 及发布收据为准。R9 内容已实际提交并推送至 private 工作分支，独立包与 ZIP 已生成、回读并从包内副本重放。没有课程提交。

| 内容 | R9 相对入口 |
|---|---|
| 最终六页报告 | `docs/report_package/prepared/20261029T001143Z_final_r4/R9_1_Research_Report.pdf` |
| 报告可编辑源、图与生成器 | `docs/report_package/report_source.md`、`build_report.py`、同一 prepared 目录 |
| 最终 13 页展示 | `docs/presentation_package/output/R9_1_Course_Presentation_final_epoch2_r1.pptx` |
| 可编辑展示源和逐页讲稿 | `docs/presentation_package/source/versions/final_epoch2_r1/` |
| 两页 proposal 与源 | `docs/proposal_package/`、`docs/PROPOSAL_R9_1.md` |
| 离线重放及外部依赖 | `docs/README_REPRODUCIBILITY_R9_1.md` |
| 主完成决定、最终成本 | `results/epoch2/completion.json`、`completion_owner.json` |
| 最终分析表与原始证据索引 | `results/epoch2/analysis/20261029T001143.079879Z/` |
| 所有主试验、生命周期和选择锁 | `results/epoch2/trials/`、`results/epoch2/lifecycle.jsonl`、`control/epoch2/` |
| 主原始日志、网表、SDC、proof | `runs/remote/`、`runs/remote_control/` |
| 当前冻结合同与 187 项软件检查 | `control/frozen/r9_1_epoch2/`、`validation/epoch2_integrated_local_tests_20261028.log` |
| epoch 1 失败与授权恢复 | `control/frozen/r9_1_epoch1/`、`results/trials/`、`control/recovery_epoch2/`、`AUTHORIZATION_R9_EPOCH2.md` |
| 原始 RTL、生成和 native/completion 实现 | `golden/`、`rtl_tools/`、`native/`、`protocol/`、`tools/`、`runtime/`、`tests/` |
| 独立物理实现、准备和实际结果 | `physical/`、`physical/final_disposition.json`、`results/epoch2/physical/` |
| 物理失败与恢复条件 | `docs/PHYSICAL_QUALIFICATION_GAP_R9_1.md` |
| 实际电路机制、映射和关键路径 | `docs/OBSERVED_MECHANISMS_R9_1.md`、`docs/mechanism_data/` |
| 原指导、课程要求及来源 | `CODEX_EXECUTION_GUIDE_ZH.md`、`docs/COURSE_REQUIREMENTS.md`、`references.json` |
| 包生成与私有 Git 说明 | `docs/package_delivery.py`、`docs/publication/PRIVATE_GIT_RUNBOOK.md` |

主实验保留 **31** 次记录（2 旧 Q + 2 替换 Q + 5 B + 18 E + 4 C），其中 **26** 次合格 PPA。E05 rotate16 的失败预检消耗一次 E 尝试，未运行 Genus；其 59.098 s 和全部 raw proof 保留。独立物理仅实际运行一次 baseline pilot：Innovus v21.16-s078_1 报 `TCLCMD-981` / `write_sdc`，未到 placement/CTS/route，未开始最终实现 proof。其失败不改写综合确认结果。

最小可比 baseline 为 1304.25390，最大可比 winner 为 1303.56864；各有四次同 epoch、同 recipe 的可比观察，严格 3 winner + 1 baseline 的最终确认全部合格。所有被测 16 个同状态 MME 组合都有合格观察。三配方交叉仅作描述；reference 和 selected recipe 相同时四格 interaction 为 N/A。这些重复不是置信区间，也不证明全局最优或搜索算法优越性。

主 owner 总区间 **15632.557 s**；旧 Q 与阶段已在其中，不再相加。独立物理 owner **278.558 s**，pilot 完整 trial **198.693 s**、native worker **161.117 s**、Innovus stage **125.876 s** 属于不同/嵌套范围。开发总时间未知，只有前段小计实测。CSV 中的 unknown 不填零。

`qualified_revised` / LVT_TT 的 RC 校准限制、物理未合格及教师批准未建立均保留。没有邮件、教师联系或课程提交。课程与工艺材料保持私有；PDK、许可、凭据、课程 checkout、工具安装与可重建缓存不进入交付。中期报告、原 epoch 和失败版本继续作为历史材料保留，不能用它们覆盖最终快照。

独立副本已完成只读重放：四张 CSV 的 31/9/31/8 行全部数值一致，4 张 PNG 图的生成身份一致，主账本有效，物理来源接纳且保留 TCLCMD-981，提示为 0。记录为 `validation/relocated_saved_evidence_replay_20261029.json`。这不新增原生试验或物理资格。实时私有属性与 push 权限记录在 `control/development/project_remote_metadata_20261029T003300Z.json`。

内容提交 `be0b501fbbffe30ad1cca9c8b8b2f1b7dbe5b9b5` 已成功推送，并由实际远端 ref 确认位于 private 仓库的 `work/r9-1-20261028` 分支。事实回执为 `docs/publication/private_content_publication_20261029.json`；完整提交/推送输出保留。独立包/ZIP 回读仍在进行，没有创建 PR 或课程提交。

最终交付依据：R1 ZIP 为 209,438,950 bytes、8,249 个归档入口（8,247 个复制输入，另加包说明/目录）。六页报告、两页 proposal、13 页展示及全部讲稿已从 ZIP 回读；R8/R7 相对布局存在，原生失败日志与四张表保留。实际包内副本重放的四张表和四张 PNG 均与原结果一致，主账本与物理失败来源有效、提示为 0。回执为 `docs/publication/package_readback_R1_20261029.json` 与 `validation/package_relocated_replay_R1_20261029.json`。后续仅以新兄弟版本导出包含交付记录的元数据刷新包；当前容器身份由外层 `PACKAGE_CONTENTS.json` 给出，不覆盖旧包。
