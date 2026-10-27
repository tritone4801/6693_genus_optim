# Baseline 与模型情况

本文件说明当前 SHA-256 / ASAP7 项目的 baseline 来源、实际结果及与 R8 的关系。数值来自随仓库保留的原始 CSV/JSON；推送仓库没有重新运行综合、证明或模型资格流程。

## 配置、模型与单位

- 设计为冻结的 SHA-256 RTL，时钟约束为 1 ns。
- 配置按 G/M/O 排列，分别表示 `syn_generic_effort`、`syn_map_effort`、`syn_opt_effort`。L/M/H/E 表示 low/medium/high/extreme；搜索域为 36 种允许组合。
- MMM 为 medium/medium/medium，HHH 为 high/high/high，HME 为 high/medium/extreme。
- 当前模型为 `ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1`，使用 ASAP7 _28 LVT/TT NLDM 及原记录绑定的技术输入。
- 面积单位统一为 **library_area**。不能直接换写为物理 μm²。

模型资格状态是 `qualified_revised`；`qualified_equivalent=false`，`independent_numeric_RC_calibration=false`。成功加载和重复性验证支持本项目当前模型下的综合实验，不构成独立数值 RC 标定、旧模型等效性、物理签核或硅验证。

来源：[资格记录](../baseline/R7/model_candidate/qualification_r7.json)、[所选输入](../baseline/R7/model_candidate/input_binding_r7/selected_inputs.json)、[原 baseline contract](../baseline/R7/model_candidate/predeclared_plan/sources/baseline_contract.json)、[字段语义](../baseline/R7/model_candidate/input_binding_r7/FIELD_SEMANTICS.md)。

## R7 实际 baseline

| 运行 | 面积（library_area） | WNS（ps） | 完整 trial wall（s） | 结果 |
| --- | ---: | ---: | ---: | --- |
| 原 `r7_fixed_MMM_1` | 未取得 | 未取得 | 68.490 | loader 调用失败；LEC 未运行 |
| `r7_repair_fixed_MMM_1` | 1305.08496 | 0 | 587.098 | PPA 可行，完整顶层 LEC 通过 |
| `r7_repair_fixed_MMM_2` | 1305.08496 | 0 | 580.420 | PPA 可行，完整顶层 LEC 通过 |
| `r7_repair_fixed_MMM_3` | 1305.08496 | 0 | 583.180 | PPA 可行，完整顶层 LEC 通过 |
| `r7_repair_fixed_HHH` | 1311.15024 | 0 | 589.937 | PPA 可行，完整顶层 LEC 通过 |

三个独立 MMM 的面积中位数为 **1305.08496**，面积相对离散度为 **0%**，setup slack 跨度为 **0 ps**，满足当时冻结的 0.1% / 5 ps 重复性门槛。四次有效运行均通过 1845 个比较点的完整顶层 LEC，包含 1806 个状态点和 33 个公开输出位。

HHH 比 MMM 中位面积增加 6.06528 library_area，即 **+0.464742%**。高 effort 在这些实际样本中没有改善面积；这不能推导所有配置的全局结论。上述 WNS=0 是报告精度下的值，不是正时序余量声明。

原失败是调用侧 Tcl library/LEF 列表表示导致的 loader 字符串比较失败，不是 PPA 不可行。修复规范化调用侧列表；原失败及其成本仍保留。R7 五次完整 trial 名额已经使用，因此 R7 的 HME 保持 `NOT_RUN`、原条件 Random C 保持 `NOT_ADMITTED`。

来源：[原始结果表](../baseline/R7/FIXED_RESULTS.csv)、[机器可读汇总](../baseline/R7/control/fixed_results_summary.json)、[修复记录](../baseline/R7/INVOCATION_REPAIR_R7.md)、[完整 R7 报告](../baseline/R7/REPORT_ZH.md)。

## R8 如何使用 baseline

R8 的 Random、BO 和成本感知 BO **各自重新付费运行 MMM 与 HHH 控制试验**，不把 R7 历史结果作为免费的训练数据或搜索起点。三个方法的新 MMM 均为 1305.08496，新的 HHH 均为 1311.15024 library_area。

R8 还单独运行固定 HME，面积为 **1304.25390**、WNS 为 0 ps、完整顶层 LEC 通过。该检查独立于三方法搜索，不进入其训练数据或时间曲线。

| R8 方法 | 最终确认配置 G/M/O | 确认面积（library_area） | 首次最优观测（s） | 确认 |
| --- | --- | ---: | ---: | --- |
| Random | MME | 1304.25390 | 4719.214 | 通过 |
| BO | HME | 1304.25390 | 2910.584 | 通过 |
| 成本感知 BO | HME | 1304.25390 | 2928.579 | 通过 |

三个确认结果相对各自新 MMM 面积下降约 **0.063679%**。BO 首次在 MME 提案达到该面积；最终平局选择还考虑实际完整 trial wall，因此被确认的配置可为后来测得的 HME。首次最优时间与最终确认配置是两个不同字段。

两种 BO 的提案顺序均为 `LLM, MMH, MME, MML, HME, HMH`，Random 为 `LML, LHL, MHE, HHL, MHH, MME`。本轮未观察到成本加权改变该六点顺序或提高最佳面积。这些结果仅支持一个 seed、固定执行顺序和共享服务器条件下的描述性比较。

来源：[R8 逐项数据](../R8/TRIALS.csv)、[R8 汇总](../R8/reports/delivery_summary.json)、[campaign 原始记录](../R8/results/r8_campaign/summary.json)、[完整中文报告](../R8/REPORT_ZH.md)。R8 的完成不改写 R7 原先的 HME / Random C 状态。

## 功能来源与文件位置

原功能验证父工程保留在 [dependencies/functional_parent/](../dependencies/functional_parent/)，包含原 experiment lock、正负测试记录、测试平台、功能解析器、RTL、NIST 向量归档和 secworks 测试来源。它是历史功能依据；R8 新运行执行的是逐次综合后的完整顶层等价证明，未把旧功能日志声明为新仿真。

[baseline/R7/](../baseline/R7/) 是原 checkpoint 的展开副本，方便直接浏览源码、模型、原始日志、网表和失败记录；[原始 R7 checkpoint ZIP](../dependencies/SHA256_ASAP7_MODEL_R7_CHECKPOINT_20261026.zip)也原样保留。

精确复现依赖原来的授权工具、PDK、环境路径及外部 Verilator 安装。历史 owner 和预算均已关闭；所有未运行、失败和费用边界按原记录保留。
