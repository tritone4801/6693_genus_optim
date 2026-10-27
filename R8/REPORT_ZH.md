# SHA256 ASAP7 三方法 R8 项目报告

交付状态：**complete**；原始 campaign 状态：complete。本文件直接汇总已保存结果，不重新执行综合或 LEC。快照时间 2026-10-27T00:23:59.670569+00:00。

## 任务与方法

本轮是 seed 11 的三方法试验：Random、固定超参数 GP-EI、成本感知 GP-EI/E[T]。统一使用 SHA256 RTL、36 种综合 effort 组合、1 ns 时钟与相同模型。每种方法独立运行新 MMM、HHH；控制试验消耗各自搜索预算。Random 使用预提交的 seed 11 顺序；BO 只学习本方法本轮数据。R7 历史数据不进入训练。

每种方法搜索工作预算 5400 s，另留同阶段 300 s 尾段，最多 12 个提案；唯一胜者另有 3900 s 确认阶段。失败及不确定启动均消耗次数和真实成本。确认失败不重新排序、不替换为其他结果。运行顺序固定为 random、bo、cost_aware；共享服务器随时间变化可能产生混杂。

BO 使用纯 Python 小规模 GP，分类 RBF 核 exp(-0.5 × Hamming 距离)、固定幅值/长度尺度及 1e-6 噪声。面积标准化最小尺度为观测均值的 1%，slack 为 5 ps，log-time 为 0.1。两种 BO 共用 EI(area) × P(slack≥0)，成本方法再除以 log-time GP 的 E[T]=exp(mu+variance/2)。零 slack 观测的可行概率可能为 0.5，这只是未校准的采集函数估计；实际可行性仍由证据、时序、电气与 LEC 结果决定。超时、截尾及证据无效结果不作为已完成运行时间训练值，其成本照常保留。

该实现是简化固定核基线。EI 来源见 [Snoek 等，2012](https://proceedings.neurips.cc/paper/2012/file/05311655a15b75fab86956663e1819cd-Paper.pdf)；本文 EI/E[T] 与其 EI×E[1/T] 不同。约束采集函数的独立模型动机见 [Gelbart 等，2014](https://arxiv.org/pdf/1403.5607)。

## 模型、单位与结论边界

模型 `ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1`，现有资格记录为 `qualified_revised`，工具版本 `21.16-s062_1`。qualified_revised 仅表示修订模型通过对应已记录资格流程；qualified_equivalent=False，独立数值 RC 校准=False。不声称与原模型等效、布局布线签核或硅验证。

面积统一报告 `library_area`，不能直接称为物理 μm²。符合现有门槛的 R8 结果中有 23 个报告 WNS=0；这表示在输出精度下达到非负门槛，不能据此声称正时序裕量。R8 LEC pass 28 个，其余/未运行 0 个；历史 R7 LEC pass 4 个。模型前后读取、原始报告及最终网表见各 trial source_result 与 runs/remote。

## 实际方法结果

| 方法 | 状态 | 提案数 | 本轮 MMM | 观测最优 | 首次最优观测 s | 确认配置 G/M/O | 确认面积 | 对本轮 MMM 改善 % | 对历史 MMM 改善 % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random | complete | 6 | 1305.08496 | 1304.25390 | 4719.214 | medium/medium/extreme | 1304.25390 | 0.064 | 0.064 |
| bo | complete | 6 | 1305.08496 | 1304.25390 | 2910.584 | high/medium/extreme | 1304.25390 | 0.064 | 0.064 |
| cost_aware | complete | 6 | 1305.08496 | 1304.25390 | 2928.579 | high/medium/extreme | 1304.25390 | 0.064 | 0.064 |

正改善表示面积下降。历史 R7 MMM 中位面积为 1305.08496 library_area，仅用作独立历史参照；不代替每个方法的新 MMM。表中的确认面积取实际确认运行，观测最优列取搜索阶段的可行结果。没有实际确认结果时保持“未确认”。HME 是 R8 单独固定检查，不属于三个方法的 warm start。

“首次最优观测”是在本快照的控制试验与提案中，首次完成恰好等于该方法最小合格面积的试验时，所记录的实际累计搜索阶段时间。它排除 HME、确认运行及曲线延长线；若没有严格优于 MMM 的结果，可以是 MMM 控制自身完成的时间，不能称作获得改进的时间。缺失时保持未获得，不用 trial wall 相加代替。

- 三个方法已记录的最优搜索面积相同，均为 1304.25390 library_area；确认结果另列，不把观测最优自动当作确认成功。
- 本次 BO 首次观测到相同最优面积的时间为 2910.584 s，Random 为 4719.214 s；BO 的该次观测早 1808.630 s。
- BO 与成本感知 BO 已执行的 6 个提案顺序完全相同：LLM, MMH, MME, MML, HME, HMH。
- 成本感知 BO 的首次最优观测为 2928.579 s。在本次最优面积及首次达到该面积的时间上，未观察到它相对 BO 的额外优势。
- 以上是单 seed、固定方法顺序、共享服务器上的观测，不能据此建立因果归因或多次试验的统计优势。

实际提案顺序（按 G/M/O，L=low、M=medium、H=high、E=extreme）：

| 方法 | 实际提案顺序 | 可行搜索试验 / 已记录搜索试验 | 最后搜索观测 s |
| --- | --- | --- | --- |
| random | LML, LHL, MHE, HHL, MHH, MME | 8 / 8 | 4719.214 |
| bo | LLM, MMH, MME, MML, HME, HMH | 8 / 8 | 4708.599 |
| cost_aware | LLM, MMH, MME, MML, HME, HMH | 8 / 8 | 4734.689 |

比较曲线使用每条记录的 `cumulative_search_elapsed_s`，包括选择、传输、解析及阶段内开销；确认时间使用 `confirmation_elapsed_s` 单列。`reports/delivery_summary.json` 保存实际观测点，`TRIALS.csv` 保存完整行。若英文图把最后已观测 incumbent 延伸到 5400 s，应以虚线表示持有值，不能当作新实验。不同方法共享的是预算上限，实际已消耗时间以 COSTS_ZH.md 为准。

## 全部已记录试验

| 轮次 | 运行 | 角色 | 证据 / LEC | 可行 | area (library_area) | WNS (s) | full trial (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R8 | r8_bo_s11_confirmation | confirmation | valid / pass | True | 1304.25390 | 0.0 | 599.752 |
| R8 | r8_bo_s11_HHH | fresh_control | valid / pass | True | 1311.15024 | 0.0 | 603.854 |
| R8 | r8_bo_s11_MMM | fresh_control | valid / pass | True | 1305.08496 | 0.0 | 587.599 |
| R8 | r8_bo_s11_random_00 | random | valid / pass | True | 1335.32388 | 0.0 | 479.002 |
| R8 | r8_bo_s11_random_01 | random | valid / pass | True | 1304.31222 | 0.0 | 597.506 |
| R8 | r8_bo_s11_random_02 | random | valid / pass | True | 1304.25390 | 0.0 | 599.000 |
| R8 | r8_bo_s11_random_03 | random | valid / pass | True | 1342.03068 | 3.8899999999999996e-11 | 576.984 |
| R8 | r8_bo_s11_random_04 | random | valid / pass | True | 1304.25390 | 0.0 | 597.863 |
| R8 | r8_bo_s11_random_05 | random | valid / pass | True | 1304.31222 | 0.0 | 596.348 |
| R8 | r8_cost_aware_s11_confirmation | confirmation | valid / pass | True | 1304.25390 | 0.0 | 610.784 |
| R8 | r8_cost_aware_s11_HHH | fresh_control | valid / pass | True | 1311.15024 | 0.0 | 602.952 |
| R8 | r8_cost_aware_s11_MMM | fresh_control | valid / pass | True | 1305.08496 | 0.0 | 597.382 |
| R8 | r8_cost_aware_s11_random_00 | random | valid / pass | True | 1335.32388 | 0.0 | 480.682 |
| R8 | r8_cost_aware_s11_random_01 | random | valid / pass | True | 1304.31222 | 0.0 | 598.443 |
| R8 | r8_cost_aware_s11_random_02 | random | valid / pass | True | 1304.25390 | 0.0 | 606.289 |
| R8 | r8_cost_aware_s11_random_03 | random | valid / pass | True | 1342.03068 | 3.8899999999999996e-11 | 581.448 |
| R8 | r8_cost_aware_s11_random_04 | random | valid / pass | True | 1304.25390 | 0.0 | 602.735 |
| R8 | r8_cost_aware_s11_random_05 | random | valid / pass | True | 1304.31222 | 0.0 | 596.199 |
| R8 | r8_fixed_HME | fixed | valid / pass | True | 1304.25390 | 0.0 | 585.556 |
| R8 | r8_random_s11_confirmation | confirmation | valid / pass | True | 1304.25390 | 0.0 | 587.685 |
| R8 | r8_random_s11_HHH | fresh_control | valid / pass | True | 1311.15024 | 0.0 | 594.668 |
| R8 | r8_random_s11_MMM | fresh_control | valid / pass | True | 1305.08496 | 0.0 | 581.378 |
| R8 | r8_random_s11_random_00 | random | valid / pass | True | 1349.56854 | 3.49e-11 | 528.763 |
| R8 | r8_random_s11_random_01 | random | valid / pass | True | 1349.99136 | 5.929999999999999e-11 | 573.134 |
| R8 | r8_random_s11_random_02 | random | valid / pass | True | 1311.15024 | 0.0 | 598.724 |
| R8 | r8_random_s11_random_03 | random | valid / pass | True | 1346.22972 | 3.49e-11 | 582.205 |
| R8 | r8_random_s11_random_04 | random | valid / pass | True | 1311.15024 | 0.0 | 595.974 |
| R8 | r8_random_s11_random_05 | random | valid / pass | True | 1304.25390 | 0.0 | 595.918 |
| R7 | r7_fixed_MMM_1 | MMM_1 | invalid / not_run | False | 未获得 | None | 68.490 |
| R7 | r7_repair_fixed_HHH | HHH | valid / pass | True | 1311.15024 | 0.0 | 589.937 |
| R7 | r7_repair_fixed_MMM_1 | MMM_1 | valid / pass | True | 1305.08496 | 0.0 | 587.098 |
| R7 | r7_repair_fixed_MMM_2 | MMM_2 | valid / pass | True | 1305.08496 | 0.0 | 580.420 |
| R7 | r7_repair_fixed_MMM_3 | MMM_3 | valid / pass | True | 1305.08496 | 0.0 | 583.180 |

## 保留失败、未完成内容与交付范围

R7 原始失败尝试及其后修复结果都保留；原 R7 的五槽里 HME 未运行、条件 Random C 未启动。R8 是另行授权的续作；即使本轮三种方法完成，也不把原条件 C 标记为完成。这里只支持单 seed 探索性比较，不支持多 seed 统计优势、全局最优或方法普遍优越结论。

当前未解决 intent：`[]`。来源缺失或矛盾：

- 无新增来源缺失记录。

成本记录见 [COSTS_ZH.md](COSTS_ZH.md)，工程入口与依赖见 [README.md](README.md)。英文 PDF 和 PPTX 由独立报告入口生成，只能描述本快照已有数据。
