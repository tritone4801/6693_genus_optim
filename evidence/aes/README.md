# 6693 AES 主版本证据索引

单赢家物理验证结论为 **FAILED_CONSTRAINTS**，流程状态为 **ROUTED**。冻结的 1 ns 条件下，setup WNS / TNS 为 -29.996 / -2460.840 ps（304 个违例端点），hold 为 -0.725 / -2.855 ps（10 个违例端点）。最终功能单元面积为 2537.51778 library_area。原始 RTL 到实际布线网表的 C2 为 **PASS_PROVEN**，等价比较点 3,019 个。 [最终物理报告](physical/validation_20261121/FINAL_REPORT.md) · [逐项判定与指标](physical/validation_20261121/FINAL_PHYSICAL_RESULT.json)

| 内容 | 仓库入口 |
| --- | --- |
| 综合与优化 | [实现](../../auto_vlsi/) · [命令](../../auto_vlsi/COMMANDS_AND_EVIDENCE.md) · [四臂报告](synthesis/REPORT.md) · [原始对比](synthesis/raw_study_mirror/report/COMPARISON_REPORT.json) |
| 独立 2×2 综合确认 | [原始结果](synthesis/raw_study_mirror/study/locked_2x2/confirmation_report.json) · [复现读回](synthesis/final_readback/TERMINAL_READBACK_RECEIPT.json) |
| 锁定输入与父级证明 | [赢家](synthesis/locked_guided_winner/WINNER.json) · [原始 C1](synthesis/locked_guided_winner/c1_certificate.json) · [原始 C2](synthesis/locked_guided_winner/c2_certificate.json) · [物理输入锁](physical/validation_20261121/WINNER_INPUT_LOCK.json) |
| 物理实现与复现 | [单赢家入口](../../auto_vlsi_postlock/validate_winner.py) · [原生命令](physical/validation_20261121/README.md) · [冻结协议](physical/validation_20261121/PHYSICAL_PROTOCOL.json) · [测试收据](physical/validation_20261121/tests/) |
| 时序、物理与功能 | [有效约束](physical/validation_20261121/CONSTRAINT_PARITY.json) · [提取覆盖](physical/validation_20261121/FINAL_RC_EVIDENCE.json) · [原始报告](physical/validation_20261121/final/winner/output/reports/route/) · [最终 C2](physical/validation_20261121/final/final_proof/consumed_certificate.json) |
| 最终设计数据 | [网表](physical/validation_20261121/final/winner/output/postroute.v) · [SDC](physical/validation_20261121/final/winner/output/postroute.sdc) · [DEF](physical/validation_20261121/final/winner/output/postroute.def) · [SPEF](physical/validation_20261121/final/winner/output/final_rc/route.spef) |
| 运行与验收 | [诊断](physical/validation_20261121/DIAGNOSIS.md) · [资源](physical/validation_20261121/EXECUTION_SUMMARY.json) · [提交后时间观察](physical/validation_20261121/final/acceptance/post_commit_observation.json) · [尝试索引](physical/validation_20261121/attempts/ATTEMPT_INDEX.json) |
| 同一赢家的先前布线 | [原报告](physical/FINAL_REPORT.md) · [封存记录](physical/final/FINAL_PHYSICAL_RESULT.json) |
| 下载 | [评估包](https://drive.google.com/file/d/1-5Hgs8e48ja9JME4Kg4T7el5J31KUk65/view) · [大小与摘要](PHYSICAL_DELIVERY_20261121.json) |

最终原生上下文为 route_live_map_20261121_02，实现版本为 `e67c37e278fef5e0b41b880c6c0068daa1ece2d8`。赢家的原生设置记录为 MHE。父级综合报告中 HHE 的标注差异已记入诊断。 [设置读回](synthesis/raw_study_mirror/study/JOINT_GUIDED/jobs/trial_0016/genus/native/settings.tsv) · [物理诊断](physical/validation_20261121/DIAGNOSIS.md)

受许可的 Liberty、LEF、QRC、Cadence 工具和数据库技术载荷通过路径和摘要绑定。 [外部输入](physical/validation_20261121/EXTERNAL_REFERENCES.sha256) · [交付布局](physical/validation_20261121/GITHUB_LAYOUT.json) · [原始综合归档](https://drive.google.com/file/d/1N_tLkVkpwI1ezbgoQm4vHU3FYoymmAgV/view)
