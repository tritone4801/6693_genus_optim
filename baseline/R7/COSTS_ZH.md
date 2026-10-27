# R7 费用与计时说明

本表来自收尾时实际终态的 [owner_costs.json](repair/native_20261026_r7/owner_costs.json)。精确原始数值及阶段起止时间以该 JSON 的 `B_phases` 和原生执行收据为准；本文不作科学结果判断。

| 阶段 | allowance_s（秒） | charged_s（秒） | unused_s（秒） |
| --- | ---: | ---: | ---: |
| B1_resources | 1200.0 | 78.75033805360351 | 1121.24966194639649 |
| B2_model | 1800.0 | 939.1151210372146 | 860.8848789627854 |
| B3_fixed | 16200.0 | 3173.251297649728 | 13026.748702350272 |
| B4_publish | 2400.0 | 413.9090688539736 | 1986.0909311460264 |

B 合计 charged_s：**4605.025825594519 秒**。unused_s 仅为 max(allowance_s − charged_s, 0)，不退款、不转移到其他阶段，也不延长原截止。

B4 已计入原有 **300.0 秒保守尾部**，用于最终组装、keeper 返回和交付。它包含在 B4 charged_s 和 B 合计中；不是额外执行时长，也不会重新开启计时。

B 原生 wall 合计（嵌套项）：2296.4153904477134 秒；原生 user+system CPU 合计：1239.644937 秒。这些数值已经嵌套在阶段费用中，**不能再与 B charged_s 相加**。CPU 与 wall 也不是同一种计量。

实际 trial 与阶段费用不同：下表 trial elapsed_seconds 来自各完整试验的本地控制记录，原生 wall/CPU 列来自其实际子阶段收据。B3 charged_s 还包含该阶段内的准备、等待、解析和其他控制工作。失败前驱仍保留其实际费用。

| 实际 trial | trial elapsed_seconds | 原生 wall（秒） | 原生 CPU（秒） |
| --- | ---: | ---: | ---: |
| r7_fixed_MMM_1 | 68.4899353981018 | 43.86640846100636 | 22.896258000000003 |
| r7_repair_fixed_HHH | 589.9366974830627 | 541.43225556891412 | 295.185362 |
| r7_repair_fixed_MMM_1 | 587.0980513095856 | 538.79082471970469 | 291.484720 |
| r7_repair_fixed_MMM_2 | 580.4200024604797 | 531.83637400809674 | 287.108592 |
| r7_repair_fixed_MMM_3 | 583.1804637908936 | 533.47029323293827 | 286.785751 |

各行原始数值见 JSON 的 `fixed_results`、`native_stage_receipts`；trial 与其子阶段互相嵌套，不能把表中各列再次累加成阶段费用。未运行项见同一 JSON 的 `not_run`。

历史 A charged_s：3136.633381303797 秒，依据 [parent_A_return.json](repair/native_20261026_r7/parent_A_return.json)。

历史 R6 B charged_s：910.2480656532904 秒，依据 [parent_R6_costs.json](repair/native_20261026_r7/parent_R6_costs.json)。A/R6 单独保留，不退款，不从本轮 B 扣除，也未混入上述本轮 B 合计。

**B1 之前的准备工作不由这份 B 账本数字表示。** B 阶段仅包含其实际记录的 measured_elapsed_s、明确记录的 prestart_measured_charge_s 和保守尾部；不得由本表推算或宣称更早研究、资料读取及软件准备的完整耗时。
