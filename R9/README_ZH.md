# SHA224/SHA256 R9.1：RTL 与综合配置协同优化

主原生实验和条件物理试验均已关闭。最终主结果为 **`complete_below_target`**：同一冻结 epoch 的最小 baseline 面积 1304.25390、最大 winner 面积 1303.56864，确认收益 **0.0525404%**，未达到 1% 目标或 3% stretch。winner 为 `combo_t1_w0_b1_d1 / MME`。

完整 sha256 顶层、SHA224/256、33 个公开输出、reset、外部延迟/吞吐及 1000 ps 合同保持不变。26 次合格 PPA 观察均有 original→最终网表证明、setup 和适用电气检查。此结论限定于 ASAP7 LVT/TT 的 `qualified_revised` 综合模型；独立数值 RC 校准尚未建立。

物理 baseline pilot 在 Innovus 导入阶段因 `TCLCMD-981` / `write_sdc` 失败。按冻结的失败停止规则，winner 和 baseline repeat 未运行；没有合格的布线后面积、时序、规则检查或最终实现 LEC 结果，H4 未评估。详见 [物理资格缺口](docs/PHYSICAL_QUALIFICATION_GAP_R9_1.md)。

## 阅读入口

- [最终交付索引](docs/PRIVATE_PACKAGE_INDEX.md)：报告、展示、数据、成本和原始证据的明确路径。
- [最终六页报告](docs/report_package/prepared/20261029T001143Z_final_r4/R9_1_Research_Report.pdf)及[可编辑源与生成器](docs/report_package/README.md)。
- [13 页可编辑展示](docs/presentation_package/output/R9_1_Course_Presentation_final_epoch2_r1.pptx)及[独立讲稿](docs/presentation_package/source/versions/final_epoch2_r1/speaker_notes.md)。
- [两页英文 proposal](docs/proposal_package/R9_1_Revised_Proposal.pdf)：方法、恢复授权及实际终态。
- [复现说明](docs/README_REPRODUCIBILITY_R9_1.md)与 [PROJECT_STATE.json](PROJECT_STATE.json)：迁移后的离线重放及真实交付状态。

## 实现与证据

`golden/` 固定原始四文件，`rtl_tools/` 生成候选，`native/`、`protocol/`、`tools/`、`runtime/` 实现实际执行、接纳与完成门槛。`physical/` 保存独立物理实现、冻结输入、实际失败与费用。`analysis/` 和 `docs/report_package/` 从保存证据生成结果与报告，不启动 EDA。

主实验保留 31 次记录：2 次原 epoch Q、2 次获准的替换 Q、5 B + 18 E + 4 C。27 次完整试验上限和原 8 小时绝对截止未延长；E05 rotate16 预检失败计一次 E 尝试。epoch 1 的退出码适配失败、恢复授权、原始日志和成本均保留。当前冻结合同为 `control/frozen/r9_1_epoch2/contract.json`；不得修改 producer、合同或旧收据。

最终分析快照为 `results/epoch2/analysis/20261029T001143.079879Z/`。`trial_results.csv` 保留全部尝试，`baseline_and_confirmations.csv` 保留对照与确认，`mapping_classes.csv` 描述映射，`cost_breakdown.csv` 列出不同费用范围，`evidence_index.json` 绑定来源；`physical_results.json` 明确物理资格失败。

主 owner 实际墙钟 15632.557 s，物理独立 owner 278.558 s。阶段、native worker、CPU 与旧 Q 明细属于不同或嵌套范围，不能重复相加。开发总费用未知，仅开发前段小计实测。软件测试与有限功能仿真不代替原生形式证明。

## 迁移与权限

独立包在 `project/` 下保留 R9、R8 与 `baseline/R7` 的相对布局。只读重放使用复现说明中的新输出目录；不重写原始绝对路径身份，不启动已关闭 owner。Cadence、许可、专有 PDK、课程 checkout 及本机 Python/Node 安装是外部依赖，不随包分发。

远程人机入口为 MobaXterm。本项目 cadpc12 例外已获用户明确授权；全局 cadpc15 指针保持原值。数字 CLI 结果不证明 Virtuoso/CIW、X11 或 Spectre 健康。课程题目修订已获用户授权，尚无教师批准证据；没有发送邮件或代交课程。
