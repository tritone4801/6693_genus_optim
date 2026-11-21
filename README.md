# EECS 6693 · AUTO VLSI AES

## 当前结果

JOINT_GUIDED 的 `trial_0016` 采用 `forward:explorer_normal`、`inverse:nist_low_depth` 和 MHE（generic medium、map high、opt extreme）。映射面积为 2053.08270 library_area，较综合基线减少 7.0129098293%，综合 setup WNS / TNS 为 0.1 / 0 ps。 [综合报告](evidence/aes/synthesis/REPORT.md) · [赢家输入](evidence/aes/physical/validation_20261121/WINNER_INPUT_LOCK.json)

单赢家物理验证结论为 **FAILED_CONSTRAINTS**，流程状态为 **ROUTED**。冻结的 1 ns 条件下，setup WNS / TNS 为 -29.996 / -2460.840 ps（304 个违例端点），hold 为 -0.725 / -2.855 ps（10 个违例端点）。最终功能单元面积为 2537.51778 library_area。原始 RTL 到实际布线网表的 C2 为 **PASS_PROVEN**，等价比较点 3,019 个。 [最终物理报告](evidence/aes/physical/validation_20261121/FINAL_REPORT.md) · [逐项判定与指标](evidence/aes/physical/validation_20261121/FINAL_PHYSICAL_RESULT.json)

全设计几何检查报告 68,352 项，连通性检查报告 2,988 项。电源连通性判定为 **FAILED**。布线后的时钟集合查询返回 0 个脚，早、晚两份逐脚时钟树报告各覆盖 2,987 个脚。 [诊断](evidence/aes/physical/validation_20261121/DIAGNOSIS.md) · [最终设计数据](evidence/aes/physical/validation_20261121/final/winner/output/)

| 内容 | 入口 |
| --- | --- |
| 综合、搜索与证明 | [实现](auto_vlsi/) |
| 单赢家物理实现和测试 | [源码](auto_vlsi_postlock/) · [运行入口](auto_vlsi_postlock/validate_winner.py) |
| 报告、数据与复现 | [评估证据索引](evidence/aes/README.md) · [原生命令与许可依赖](evidence/aes/physical/validation_20261121/README.md) |
| 评估下载 | [Google Drive](https://drive.google.com/file/d/1-5Hgs8e48ja9JME4Kg4T7el5J31KUk65/view) · [交付摘要](evidence/aes/PHYSICAL_DELIVERY_20261121.json) |

本次实验覆盖预测性 ASAP7 LVT TT 与绑定的 RC 模型及 Cadence 检查器。原始设计的物理对照未列入本次实验。
