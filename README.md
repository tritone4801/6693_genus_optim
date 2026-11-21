# EECS 6693 · AUTO VLSI AES

## 当前结果

四臂综合实验锁定 JOINT_GUIDED 的 `trial_0016`。该设计采用 `forward:explorer_normal`、`inverse:nist_low_depth` 和 MHE，映射面积为 2053.08270 `library_area`，较综合基线下降 7.0129098293%，setup WNS / TNS 为 0.1 / 0 ps。 [综合报告](evidence/aes/synthesis/REPORT.md) · [锁定输入](evidence/aes/synthesis/locked_guided_winner/WINNER.json)

单赢家物理上下文 `route_frozen_2118_03` 已完成布线、RC 提取和最终等价证明。1 ns 下 setup WNS 为 −29.996 ps，hold WNS 为 −0.725 ps。封存的流程状态为 `ROUTED`，验证状态为 `INCOMPLETE_EVIDENCE`。 [物理报告](evidence/aes/physical/FINAL_REPORT.md) · [原始封存结果](evidence/aes/physical/final/FINAL_PHYSICAL_RESULT.json)

11 月 21 日的单赢家实现已通过楼层规划、电源网格和 CTS 预检。76 个信号引脚全部通过，2,987 个时钟脚全部追溯到主时钟。最终上下文 `route_live_map_20261121_02` 已从锁定的 MHE 网表启动。 [预检结果、最终版本与原生记录](evidence/aes/physical/validation_20261121/)

| 内容 | 入口 |
| --- | --- |
| 综合、搜索、证明实现 | [auto_vlsi](auto_vlsi/) |
| 单赢家物理实现、模板与测试源码 | [auto_vlsi_postlock](auto_vlsi_postlock/) · [validate_winner.py](auto_vlsi_postlock/validate_winner.py) |
| 报告、关键数据、原生收据与复现入口 | [AES 证据索引](evidence/aes/README.md) |

## 复现

仓库保留 AES 流程调用的共享 Genus 模板、物理解析器和模型读取代码。原生执行需要报告所列的 Cadence 工具、许可证和受保护的 ASAP7 输入。 [命令与证据](auto_vlsi/COMMANDS_AND_EVIDENCE.md) · [物理复现](evidence/aes/physical/README.md)
