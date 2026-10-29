# R9 研究依据、采用机制与范围边界

资料核对日期：2026-10-28。机器可读出处见 `../references.json`。本文件记录重构决策的依据；1%–3% 是待验证的工程目标，不是文献给出的保证，也不是本轮已经取得的结果。

## 1. 课程边界与原提案的替代关系

本轮已读取 **L03-project-ideas.pdf 全文 28 页**。[L03 原课件](https://drive.google.com/file/d/1eUntwwQMWp8-z9qhHFsdCCLwpvcsGYgx/view) 第 4–8 页提供 Genus、Innovus、ASAP7 参考流程、流程优化与资源感知等方向；它不等于所有项目都必须完成全部工具、LEC 或某种搜索算法。第 25–26 页要求约两页提案并区分 commit 与 stretch，第 25–28 页进一步组织结果、交付、资源、风险和时间表。本轮按用户明确的新边界保留课程工具链和工艺，而不是把课件例子扩写成额外课程要求。[R01]

两份历史提案均以 **Compute-Budget-Aware Bayesian Optimization for Timing-Constrained Logic Synthesis** 为题，原先承诺固定 RTL，并比较 Random、标准 BO 和运行时间感知 BO；第二 benchmark 和选择性 Innovus 验证属于 stretch。这些是项目原提案承诺，不是课程统一要求。[R02]

用户于 2026-10-28 授权改变除课程工具链和工艺之外的项目构想。因此 R9 在项目执行层面替代原来的固定 RTL／三方法主线：主问题改为**保持接口、逐周期功能和既定时序要求的受验证 RTL／综合流程优化**；以小范围结构化探索和强静态对照争取 1%–3% 面积下降。原始提案、R7/R8 数据和失败记录保留。新题目与修订提案可据此准备，但本授权不构成教师已批准修订的证据。

equal-budget、完整费用记录、Random 对照继续保留，因为它们有助于公平评价；不是因为旧提案不可修改。不得把流程重构获得的面积下降全归于 BO，也不得把未获 native 证明的变体写成完成结果。

## 2. 研究与开源实现如何转化为本项目动作

| 来源 | 可核验的相关事实 | R9 采用的机制 | 本轮不采用或暂缓的内容 |
|---|---|---|---|
| [secworks SHA256 RTL](https://github.com/secworks/sha256) [R03] | 压缩函数含多操作数加法、Ch/Maj；消息扩展含 16×32 位窗口与选择逻辑。 | 以归档 RTL 为 golden；尝试保持状态边界的算术分组、布尔因式分解、显式选择结构。 | 不用上游滚动版本替换归档输入，不改变对外协议或每块延迟。 |
| [OpenTitan HMAC/SHA-2](https://opentitan.org/book/hw/ip/hmac/doc/theory_of_operation.html) [R04] | 官方实现采用消息调度 FIFO／窗口，并有可查阅的 SHA-2 primitive。 | 作为可选 queue／窗口重组的结构参考。 | 不宣称可直接移植、面积必降或与当前接口自动等价；该候选需完整 sequential proof，属于后续可选 lane。 |
| [Cadence Genus 官方产品说明](https://www.cadence.com/en_US/home/resources/product-briefs/genus-synthesis-solution-pb.html) [R05] | 工具已有 datapath 结构选择，且与 Innovus 共享物理优化基础。 | 优先尝试能改变实际电路的有限 RTL／recipe 组合；继续复用成熟综合器。 | 不把厂商最大收益当本设计预期，不开发替代商业综合器的大型系统。 |
| [Cadence Conformal 官方说明](https://www.cadence.com/en_US/home/resources/datasheets/conformal-equivalence-checker-ds.html) [R06] | L、XL 等配置面向不同复杂度的 equivalence 验证，复杂 datapath 支持有产品配置差异。 | 同状态变体优先；每个最终候选必须相对原始 golden 完整证明。 | 不假定现有许可证已覆盖所有状态变换或复杂算术证明；timeout／unsupported 不等于功能不等价。 |
| [Genus 21／SHA256／ASAP7 开源教程](https://github.com/Centre-for-Hardware-Security/tutorial_genus) [R07] | 提供 HHE effort recipe，也展示自动 clock gating。 | 将 HHE 加入预注册静态对照；作为现有栈的实践参考。 | gating 暂缓；教程数值与单位不替代本项目模型、约束和库资格。 |
| [FIST，ASPDAC 2020](https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf) [R08] | 工业部分对成熟手调结果报告约 1.83%／1.43% 面积改善，但使用约 200 次试验及更大物理参数域。 | 先筛查有影响的动作，再细化；以较强工程基线衡量小幅收益。 | 不复制其大样本、跨设计学习、并行资源规模，不据其数字保证本项目收益。 |
| [HyBO／Enhanced Explorer，TCAD 2026](https://www.cse.cuhk.edu.hk/~byu/papers/J159-TCAD2026-HyBO.pdf) [R09] | 研究 Genus／Innovus 的 27 个混合参数和多目标优化，强调参数交互与设计差异。 | 保留少量成对组合实验，避免仅靠单因素筛查断言无交互。 | 不立即引入 27 维搜索、attention 模型或多目标 hypervolume，不将 Pareto 面积收益当固定时序收益。 |
| [ORFS AutoTuner](https://openroad-flow-scripts.readthedocs.io/en/latest/user/InstructionsForAutoTuner.html) [R10] | JSON 参数域、统一 metrics、sweep／tune 和多种搜索策略接口。 | 分离 action registry、evaluator、搜索策略与 trial ledger；保存失败及耗时。 | 不替换 Cadence 工具链；不照抄允许修改 SDC 的示例参数。 |
| [Berkeley Hammer ASAP7 实现说明](https://github.com/ucb-bar/hammer/blob/master/hammer/technology/asap7/README.md) [R11] | 明确记录部分 ICG／LEF 与物理视图问题，并维护工艺相关限制。 | 保留工艺视图匹配、dont-use 和物理验证边界；资格确认必须绑定实际库版本。 | 不直接搬运不同发行版 blacklist，也不为取得更小面积取消已有物理限制。 |

上表借鉴的是可执行机制和比较方法。来源使用不同设计、工艺视图、验证标准或预算时，其收益不可直接相加或作为 R9 的效果预测。

## 3. 主路线：保留状态边界，改变组合实现

当前最可控的范围是：保持寄存器、reset、控制状态和事务时序，改变寄存器之间的组合实现。多操作数加法的结合顺序、Ch/Maj 等价表达及显式译码选择器具有数学或布尔等价基础；但在真实库上可能被 Genus 重新归一化，也可能增大面积或恶化时序。当前生成器未实现显式 CSA，该选项留待后续独立评估。因此每个变体都是待测假设，不能因为 RTL 更短或逻辑层数看似更少就判定更好。[R03,R05,R06]

变体生成必须绑定本地归档文件的精确 hash、位宽、无符号／有符号语义和溢出规则。上游 secworks 与 OpenTitan 仅作设计参考，不是本项目输入身份。局部数学检查和仿真用于尽早发现错误；最终工程结果仍要求原始完整顶层 golden 到候选实现的 Conformal 证明，并满足同一 SDC 和电气检查。

queue／消息窗口重组可能改变内部状态对应关系；即使最终摘要一致，也不足以证明所有允许的输入序列、reset、中断和控制交互一致。该 lane 只在证明能力、参考关系与预算明确后启用，不能靠删除比较点或约束正常输入来得到 pass。[R04,R06]

## 4. baseline 与贡献归属

R9 的强静态基线定义为：**在新的同条件 native 运行中，对原始 RTL 的 MMM、MME、HHE 三种预注册 recipe，取完整验证通过的最小面积**。HHE 来自接近当前工具／设计／工艺的公开实践；MME 保留已有实测较强 recipe。历史 MMM 和 MME/HME 结果继续作连续性参考，但不代替本轮基线测量。[R07,R12]

基线不可为了放大百分比改成较差 low-effort recipe；优化域也不能在观察结果后悄悄修改。若某个原始 RTL 静态配置无法完成或未合格，明确保留状态和成本，不将其面积设为零或直接当作可行参照。

应分别报告：

1. **工程改善**：重构候选相对上述强静态基线的面积下降。
2. **搜索策略贡献**：同一合法候选域、相同允许历史和相同实际预算下，结构化方法相对 Random 的额外收益／到达目标时间。
3. **物理保留程度**：少数最终候选经过一致 Innovus 流程后的 cell-area 与 setup／hold 结果；没有该证据时只报告综合结果。

1%–3% 适用于第一项工程目标；第二项可能为零，仍须如实报告。如果后续启用 gating，应把原始 RTL 的合理 gated 静态 recipe 纳入当时的新强基线，并建立新的实验协议，不能把标准设置本身的收益全部归于搜索算法。

## 5. 为什么当前暂缓 clock gating 和大规模 P&R 搜索

clock gating 有明确公开实践依据，可能削减使能 mux，但当前 R8 evaluator 明确要求 `generated_clock == false`、`clock_count == 1`，并拒绝新增 clock／gating endpoints。当前归档也没有可直接复用并已验证的 Innovus 执行脚本。[R07,R12]

因此 R9 不把 gating 开关直接塞入现有 runner。启用前需要独立完成 ICG 功能模型／Liberty／LEF 配套、gating-aware LEC、时钟与 enable 覆盖、CTS 后检查以及结果解析资格。Hammer 的工艺记录进一步表明，某些 ICG 物理视图有实际限制，不能仅靠综合成功判定可用。[R11]

Innovus 保留为选定最终候选的验证方向。必须先建立并测量一套固定 baseline 流程，再决定可负担的候选数。不得宣称已经完成 routed signoff、hold closure、reset recovery/removal 或独立 RC 精度标定；已资格通过的逻辑／PLE 比较与后续物理结论保持各自范围。

## 6. 实验设计与可实现性判断

FIST 和 HyBO 共同说明，更宽的动作集合及参数交互值得研究；它们没有证明小样本下更复杂模型必胜。R9 因而采用小 portfolio、少量有效交互和有限邻域细化，让计算投入先回答“是否存在可利用的电路改善”。旧 36 点 effort 域的数据保留，但补全它不再压过新动作资格与强基线建设。[R08,R09]

ORFS 的结构可以用轻量配置／记录接口吸收，无需迁移工具或引入新的集群。每个 trial 保留实际配置、原始 golden hash、候选 hash、工具／工艺视图身份、SDC hash、完整结果状态和费用。EDA 开销、证明开销、complete-trial wall 和 owner elapsed 分别记录；查表重放不得称为新的在线加速。[R10,R12]

新原理、命令属性或流程扩展首先经过资格确认，再进入冻结域。搜索没有找到 1% 时，应报告不足 1% 的真实收益与费用；不得降低功能、吞吐率、时序、工艺或验证口径来补足目标。

## 7. 出处与本轮证据状态

- **R01**：L03 课程原文，本轮直接读取；L02 等补充出处来自归档课程索引，未在本文件写作时重新宣称逐页复核。
- **R02**：两份原提案的文件身份、日期及承诺，依据归档 `COURSE_AND_PROPOSAL_REQUIREMENTS_ZH.md` 核对；本轮明确以用户授权替代其中可修改的研究范围。
- **R03–R11**：公开原始代码、项目官方文档、原始论文或厂商官方材料；URL 与适用边界记录在 `references.json`，未嵌入内部检索编号。
- **R12**：`SHA256_GENUS_IMPLEMENTATION_EVAL_20261027_R1.zip`，SHA-256 为 `ea60589cab081a4da450b46b65a78787c32a52d1c35291a24422be3bd989820c`；包内声明 commit 为 `ec6725e39dbabb1a3001ed3b541b8bfd24ee6950`，本轮未把它冒充已验证的当前 GitHub HEAD。

本文件完成的是研究依据与范围决策。新的 native 面积、LEC 和物理实现结果必须由后续带原始证据的执行记录给出。
