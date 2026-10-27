# SHA-256 / ASAP7 R7 解阻记录

日期：2026-10-26。**已解除模型加载与调用阻塞，取得三个一致的 MMM 基线及一个有效 HHH 结果，均通过完整顶层等价证明。** 原五槽仍缺 HME，Random C 未启动；本交付不是原计划全部完成或 canonical promotion。

## 范围与连接

本轮依据用户“尝试自行解决blocking，授权你使用任何你认为最优的方案”继续。保留 R6 失败、已关闭 owner 和全部既有费用。沿既定 cadpc12 / sh4801 配置，从 MobaXterm SSH 进入，用 WSL/OpenSSH 执行结构化控制。本任务为数字 Genus / Conformal 流程；未启动 Virtuoso、CIW 或 Spectre。

课程技术输入直接从远端读取，不修改 PDK。远端 `/workdir` 工作副本无持久性承诺，已完成作业的原始报告回传本地。当前设计仍为冻结的 SHA-256 RTL、ASAP7 LVT/TT、1 ns 时钟和既定离散 effort 域。

本轮 SSH 命令往返已验证。全部已启动 Genus/Conformal 作业均已确认终态且无剩余自有进程；不以 MobaXterm 窗口或 SSH 成功代替 Virtuoso/CIW/Spectre 健康证明。

## 实际修正

1. R6 在未读入和展开设计时调用 `report_ple`。R7 绑定小型 HDL，先 `read_hdl`、`elaborate`，确认设计存在后抓取完整 getter 和 PLE；失败返回非零。
2. 使用真实 `get_db sites` 输出核对 LEF SITE 的宽高；完整保留十个 routing 对象的双轴几何。Pad 通过明确的 `none` 映射排除；LISD 保留为技术文件特有层，不制造 LEF 对象或零 RC。
3. 两次本地调度检查发现 v2 清单与旧接口不兼容，均发生在 native admission 前。修正后的 `r7_model_native_v3.py` 精确核对 fixture 投影，原 controller、失败原因和原操作截止时间保留，未额外启动 EDA。
4. 修正评估器将 PLE “Site size”误等同 SITE 高度的错误。第一次评估保留；补充源文档后重新评估同一份原始结果，不修改冻结模型预期。
5. `r7_model_native_v4.py` 及固定入口采用原作业截止时间覆盖完整观察，修正旧 45 秒客户端窗口会提前返回未决状态的问题；原生时间限额未延长。完整 trial 缺少的 owner/计划/输入绑定也在首次 admission 前补齐并验证。

## 自行查找的资料及解释边界

当前安装的 Genus / LEF 文档、课程源文件和实际输出是本轮新增依据，详见 [字段语义说明](model_candidate/input_binding_r7/FIELD_SEMANTICS.md)。

- SITE 原始尺寸为 0.216 × 1.08 μm，由 LEF 和 native getter 双方核对。
- PLE “Site size”实测为 1.224 μm，作为独立的原生诊断量保留。没有找到其与 SITE 高度的等式，不声称已校准该字段。
- Pad 的源文件未显式定义 OFFSET；安装文档允许软件选择偏移。实际诊断值 0.16 是工具观测，不把 pitch/2 当成强制规则。
- Pad 的 SPACINGTABLE 最小间距为 8；逐条保留并核对相关 PHYS 警告，未使用通用忽略规则。
- 显式金属对应关系沿用已有 [Hammer 固定版本来源](https://github.com/ucb-bar/hammer/blob/516aedb55385e9e3d9237738db5c8c2978e6475c/hammer/technology/asap7/lefdefLayer.map)及安装工具的 CCL / `none` 说明。这些支持加载与映射语义，不构成独立数值 RC 校准、硅验证或物理签核。

## 模型阶段

首个真实加载已完成：31.266232149 秒，CPU user+system 16.319107 秒，退出 0。完整 M1–M9 R/C 均为正值，映射、十层几何、SITE、单位与源文件条件相符，运行前后输入一致，无剩余自有进程。

独立决定为 `valid_for_repeat`，见 [第二版评估](model_candidate/predeclared_plan/load001_validation_02.json)。这是允许第二次加载的决定，不能单独当作模型资格或完整 SHA 成功。

第二次加载和 tiny 也均已完成，独立检查及正式资格重放通过。正式回执为 [qualification_r7.json](model_candidate/qualification_r7.json)，状态 `qualified_revised`，三次真实成功探针，零失败原生探针。

| 探针 | 原生 wall / 秒 | CPU user+system / 秒 | 结果 |
|---|---:|---:|---|
| load001 | 31.266232149 | 16.319107 | 完整源条件验证通过 |
| load002 | 31.309226635 | 16.795771 | 与首个独立进程的模型状态一致 |
| tiny001 | 44.443775673 | 23.069376 | 成功生成映射网表和报告；与两次加载的模型状态一致 |

微型综合使用 27 个所选库单元，报告和网表计数一致。CPI-506 仅在已绑定的无 power-intent 夹具上下文中按安装文档处置；第一次未决评估保留，不推广为忽略任意 CPI 警告。

此资格验证实际加载、输入身份、源条件和上述模型状态的重复一致性；不是旧模型等效声明，也不是独立 RC 数值校准。其 `independent_numeric_RC_calibration` 和 `qualified_equivalent` 均为 false。

B2 实际计费 939.115121037 秒；其中原生 wall 合计 107.019234457 秒、CPU 合计 56.184254 秒是嵌套分项，不再与 owner wall 相加。当前模型结论由 `qualification_r7.json` 及其引用的 R7 原始执行支持；目录中继承的 R6 材料仅保留为历史来源。

## 首次完整 SHA 调用失败及有界修复

原 `r7_fixed_MMM_1_syn` 在 loader 的输入读回字符串比较处退出 3，原生 wall 43.866408461 秒，CPU 22.896258 秒，所属进程均已结束。未进入实际 SHA 综合，未生成可供 LEC 的完成网表，因此不能解释为 PPA 不可行。

本地 Tcl 重放实际请求，确认调用侧 `SHA_LIBRARIES`、`SHA_LEFS` 含多余 `{path}`：路径元素及顺序相同，字符串表示不同。最小修复仅规范化调用侧两组列表，保留 loader、技术输入及模型资格原样。

具体恢复约束见 [INVOCATION_REPAIR_R7.md](INVOCATION_REPAIR_R7.md)。仍使用原 B3 owner、原截止时间和最多五次完整 trial 的总数；已失败的一次不退款。剩余至多四次按修正 MMM₁→MMM₂→MMM₃→HHH 运行，原可行性与重复性条件继续生效。HME 明确无剩余次数，不能声称完整五槽或启动 Random C。

## 首个可用完整 SHA 基线

修正 MMM₁ 已取得有效原生 PPA 和完整顶层 Conformal 等价证明，[完整结果](control/fixed_recovery/r7_repair_fixed_MMM_1/result.json)为 `evidence_status=valid`、`preservation_status=pass`、`eligible=true`，无未决诊断。

- 映射面积：1305.08496 **library_area**。这是冻结目标所采用的库面积单位，不擅自改写为物理 μm²。
- 冻结时钟：1 ns；最差 setup 裕量：0 ps。通过冻结的可行性判定，但没有正裕量余量，不构成多角、布线后或鲁棒性闭合。
- 完整顶层 LEC：通过；包含 1806 个状态点和 33 个公开输出位。
- 原生综合阶段：501.252553464 秒；原生证明阶段：37.538271256 秒。完整 trial 的实际控制 wall 为 587.098051310 秒，原生阶段是其中嵌套分项。

三个独立 MMM 均已完成：面积均为 1305.08496 library_area，最差 setup 裕量均为 0 ps，PPA 可行，1845 个比较点的完整顶层等价证明均通过。实际面积相对离散度为 0%，setup 裕量跨度为 0 ps，满足冻结的 0.1% / 5 ps 门槛。

HHH 也已完成且有效可行，完整顶层 LEC 通过 1845 个比较点。最终比较如下：

| 实际结果 | 面积 / library_area | 最差 setup 裕量 / ps | 完整 trial wall / 秒 | PPA / 完整 LEC |
|---|---:|---:|---:|---|
| 原 MMM₁ 调用失败 | — | — | 68.490 | 加载失败 / 未运行 |
| 修正 MMM₁ | 1305.08496 | 0 | 587.098 | 通过 / 通过 |
| 修正 MMM₂ | 1305.08496 | 0 | 580.420 | 通过 / 通过 |
| 修正 MMM₃ | 1305.08496 | 0 | 583.180 | 通过 / 通过 |
| HHH | 1311.15024 | 0 | 589.937 | 通过 / 通过 |

HHH 相对 MMM 中位面积增加 6.06528 library_area，即 **+0.464742%**。本次已测的 MMM/HHH 配置中，MMM 面积更小；高 effort 没有带来本次面积改善。此结论只覆盖这些实际样本，不代表全局最优或随机搜索胜者。

四个有效完整试验均通过覆盖、电气清单及单元/策略核对，setup、max-capacitance、max-transition、fanout 违反计数均为 0；没有未分类功能端点、未解析单元或非预期 latch。保留 [MMM₁ 最终网表](runs/remote/r7_repair_fixed_MMM_1_syn/native/final.v)、[实际 SDC](runs/remote/r7_repair_fixed_MMM_1_syn/native/final.sdc)、[setup 报告](runs/remote/r7_repair_fixed_MMM_1_syn/native/setup_worst.rpt)及 [HHH 完整结果](control/fixed_recovery/r7_repair_fixed_HHH/result.json)。

逐次数据汇总见 [FIXED_RESULTS.csv](FIXED_RESULTS.csv) 与 [机器可读汇总](control/fixed_results_summary.json)。原失败及其费用完整保留；HME 为 `NOT_RUN`，Random C 为 `NOT_ADMITTED`。

## 条件 Random 的后续依赖

Random C 本轮不启动：原五槽要求中的 HME 尚无剩余 admission 名额，且现有 C 消费器仍要求旧 v3/v4 模型回执和本地技术输入准备路径。R7 使用真实远端 before/after 输入验证及显式 gzip 来源链，不能通过改标签伪装为旧回执。

已留下只读梳理所得的 [最小兼容方案](control/random_compatibility/PLAN_ZH.md)。方案建议复用原提案顺序、预算与 publisher-return/R0 机制，增加明确的远程证据消费分支；尚未实施或验证该桥接，也未把后续依赖写成 READY。

## 成本与本地交付

B1 实际计费 78.750338054 秒；B2 为 939.115121037 秒；B3 为 3173.251297650 秒。B3 的 2189.396155991 秒原生 wall 和 1183.460683 秒 CPU 是嵌套分项，不能再次相加。五次完整 trial 名额全部使用，其中一次为保留的调用失败，四次为有效结果。

B4 收尾使用原定 300 秒保守尾部。最终阶段费用、剩余 allowance、历史 A/R6 费用与计时边界见 [COSTS_ZH.md](COSTS_ZH.md) 和 [owner_costs.json](repair/native_20261026_r7/owner_costs.json)。B1 之前的软件/资料准备不由这份 B 账本完整表示。

交付包保留本轮源代码、RTL、实际输入引用、原始报告、网表、证明、失败、结果表和 owner/keeper 返回；不含外部课程 PDK payload，不声称可脱离课程环境离线重跑。Genus 原始 stderr 中的 OS 支持提示也保留，未宣称平台认证或物理签核。
