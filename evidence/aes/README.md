# 6693 AES 主版本证据索引

主版本包含综合与搜索实现、单赢家物理实现、复现入口，以及两阶段的报告和关键原始记录。物理证据以 cadpc12 上已封存的 `route_frozen_2118_03` 为准。

| 内容 | 仓库入口 |
| --- | --- |
| 综合与优化源码 | [auto_vlsi](../../auto_vlsi/) · [命令与证据](../../auto_vlsi/COMMANDS_AND_EVIDENCE.md) |
| 物理实现、原生 Tcl 与测试 | [auto_vlsi_postlock](../../auto_vlsi_postlock/) · [单赢家入口](../../auto_vlsi_postlock/validate_winner.py) · [保留的测试收据](physical/tests/) |
| 四臂综合结果 | [英文报告](synthesis/REPORT.md) · [原始对比](synthesis/raw_study_mirror/report/COMPARISON_REPORT.json) · [面积与时间图](synthesis/final_readback/figures/comparison_anytime.svg) |
| 独立 2×2 | [原始确认结果](synthesis/raw_study_mirror/study/locked_2x2/confirmation_report.json) · [复现读回](synthesis/final_readback/TERMINAL_READBACK_RECEIPT.json) |
| 锁定赢家与约束 | [赢家元数据](synthesis/locked_guided_winner/WINNER.json) · [原始 C1](synthesis/locked_guided_winner/c1_certificate.json) · [原始 C2](synthesis/locked_guided_winner/c2_certificate.json) · [物理输入锁](physical/WINNER_INPUT_LOCK.json) |
| 布线后的物理结论 | [英文报告](physical/FINAL_REPORT.md) · [原始封存判定](physical/final/FINAL_PHYSICAL_RESULT.json) · [命令与许可依赖](physical/README.md) |
| 终态关键数据 | [网表](physical/final/winner/output/postroute.v) · [SDC](physical/final/winner/output/postroute.sdc) · [DEF](physical/final/winner/output/postroute.def) · [SPEF](physical/final/winner/output/final_rc/route.spef) · [终态 C2](physical/final/final_proof/consumed_certificate.json) |
| 历史 8 小时 AES 研究 | [英文报告](historical_8h/report/REPORT.md) · [数据](historical_8h/data/) |

## 版本与归档

- 综合证据来自 `65a4b910595572334725c06cada47132678eca3e`。历史报告原文中的 `HHE` 描述与 `trial_0016` 的原生设置存在差异。该锁定赢家使用 **MHE**，即 medium、high、extreme。历史 2×2 的 HHE 角点按原记录保留。 [原生设置](synthesis/raw_study_mirror/study/JOINT_GUIDED/jobs/trial_0016/genus/native/settings.tsv)
- 物理运行源码是 `0eda8295a6e9e3752d9f52d4781a5441103bdfea`。其最终输出和后提交时间观察随封存判定保留。 [物理协议](physical/final/PHYSICAL_PROTOCOL.json) · [验收时间观察](physical/final/acceptance/post_commit_observation.json)
- 本仓库保存四臂数据库、事件、验收与方法报表，以及锁定赢家和 2×2 的关键原生文件。完整原始综合交付包含补充原生日志、全量清单与离线重放所需的其余文件。 [原始综合归档](https://drive.google.com/file/d/1N_tLkVkpwI1ezbgoQm4vHU3FYoymmAgV/view)
- 早期物理评估包记录的是 2026-11-09 21:56:40 ET 的运行截点。本仓库的 `physical/final/` 提供后来封存的终态。 [历史截点评估包](https://drive.google.com/file/d/1eQQqBpjlhdFoUxoOAkc3PdKPf8JnlOfx/view)

归档路径和摘要保留原记录。许可证、Cadence 工具、受保护的 Liberty、LEF、QRC 和物理数据库中的技术载荷通过绑定引用。Git 中可直接读取网表、约束、DEF、SPEF、物理报告和证明收据。 [受保护输入](physical/EXTERNAL_PROTECTED_INPUTS.json)
