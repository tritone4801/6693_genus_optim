# 指导 Codex 完成 SHA224/SHA256 R9.1 项目的执行指南

版本：R9.1，2026-10-28。适用项目：`https://github.com/tritone4801/6693_genus_optim`。本文件是项目执行说明，不是已完成实验报告。它与 `R9_1_EXECUTION_POLICY.json` 一起规定后续实施和验收。

## 0. 给执行者的任务

在现有项目基础上完成可复现的 RTL 与综合配置协同优化研究：保留完整 SHA224/SHA256 行为、1 ns 合同、现有 Cadence 工具链和 ASAP7 工艺，争取相对预声明原 RTL 基线的 1% 面积改善，3% 为伸展目标。完成原生流程、实际试验、失败与成本记录、独立确认、条件物理检查及课程交付；不要停留在计划或空目录。

用户已授权重构项目构想、baseline 和实现方法。常规本地实现、测试、分析、修复和已具备环境/准入条件的有界实验应持续推进，不必重复询问是否继续。现有操作系统、许可证、资源、远程访问与执行准入仍须遵守。实际访问阻塞时完成所有不受影响工作，报告所缺的具体入口；不得伪造结果、修改安全规则或绕过权限来继续。

本轮深评修订的是执行优先级和证据要求，不改写 R7/R8 历史结果。若旧项目文件的“固定 RTL、必须比较三种 BO”与本轮范围冲突，记录范围修订依据；不要因此删除旧证据或绕过运行底座的安全检查。课程工具链/工艺边界继续保持。题目修订稿不等于教师批准，最终课程格式与提交日期以实际课程材料为准。

## 1. 必须先知道的当前状态

### 1.1 已有且可复用

- R9 种子包已实现固定 golden 的候选生成器、16 个同状态 RTL 组合、3 个 recipe 的 48 动作 catalog、离线选点器和通用 audited-receipt 分析器。
- 原 R9 软件测试 47 项通过；16 个同状态与 8 个 look-ahead queue 组合通过同一有限顶层仿真套件。
- 本指南包新增 `rotate16` 实验原型、顶层/关系/负向回归记录、R8 28 个 trial 的网表重复审计。
- 原 R8 有可复用的 remote runner、预算、ledger、锁、进程身份、资源 gate、原生面积/时序 parser 和 Conformal 证明底座。

### 1.2 尚未完成，必须实施

- 可执行的 R9.1 native adapter 和新 owner。
- 原始 golden / candidate 分离后的原生资格验证。
- 包含技术内容、producer、owner、phase 等身份的真实 contract。
- 机器化 campaign completion gate。
- rotate16 进入生产生成器与候选资格流程。
- R9.1 新 baseline、候选 Genus 面积、完整 Conformal 证明和 Innovus 结果。

现有环境对 GitHub 读取曾返回 404，也没有可用 cadpc SSH profile；这只是本次交付环境的观察。进入用户实际工作环境后重新只读核查，不把旧阻塞假定为永远存在。

### 1.3 来源身份

| 项目 | 已核验值 |
|---|---|
| 原实现归档 | `SHA256_GENUS_IMPLEMENTATION_EVAL_20261027_R1.zip` |
| 原归档 SHA-256 | `ea60589cab081a4da450b46b65a78787c32a52d1c35291a24422be3bd989820c` |
| 归档声明的 repo commit | `ec6725e39dbabb1a3001ed3b541b8bfd24ee6950`，不是已验证的当前 HEAD |
| 随附 R9 种子 ZIP | `source_packages/AUTO_VLSI_R9_20261028.zip` |
| 种子 ZIP SHA-256 | `236889d274ab7f245f1e74657875a3677cc5d0e0bf76534c423535088d146b6d` |
| Golden 文件 | `sha256_k_constants.v`、`sha256_w_mem.v`、`sha256_core.v`、`sha256.v` |
| Golden 逐文件 hash | 种子包 `config/source_provenance.json` |

原归档地址：<https://drive.google.com/file/d/1ADgu_mq2A-JGhrZ-eSyw-FWdGYAkR3ST/view>。不要把滚动 upstream master 当作固定实验输入。

## 2. 先落地的项目结构与工作记录

进入实际 checkout，先读取当前 `AGENTS.md`、课程材料、README、R8 状态和用户未提交改动。检查 `git status --short`、HEAD 与路径；不要强制 reset/clean，不覆盖用户工作。使用独立分支或已有授权的隔离工作区完成本项目。

推荐在现有 repo 下建立 `R9/`，保留 `R8/`、`baseline/R7/` 和原 owner/ledger。种子包顶层 `AUTO_VLSI_R9/` 的内容放入新 `R9/` 前先比较已有文件；不要盲目覆盖已经更新的 R9。若源码版本变化，重新核对 golden 来源与实验 epoch。

建议结果结构如下；这是目标布局，可按现有规范作小幅调整，并记录映射：

| 路径 | 必须承担的职责 |
|---|---|
| `R9/docs/` | 范围、研究假设、运行说明、决定记录与最终报告源 |
| `R9/config/` | 固定合同、recipe、候选域、预算、source/producer manifest |
| `R9/golden/` | 固定原始四文件，仅用于 golden |
| `R9/rtl_tools/` | 受 hash 约束的候选生成、验证与 manifest |
| `R9/native/` 或 `R9/tools/` | 新 adapter、owner、生命周期与实际运行入口 |
| `R9/protocol/` | 原生收据消费、campaign 完成门槛 |
| `R9/runs/<campaign>/<operation>/` | 独立原始日志、输入、网表、证明与执行收据 |
| `R9/results/` | 从已审计原始记录导出的 JSONL/CSV/图表 |
| `R9/PROJECT_STATE.json` | 当前阶段、阻塞、预算、未终止操作、下一步 |
| `R9/DECISIONS.md` | 每次范围、映射分支、证明 policy 和环境变更的理由 |

每完成一个有意义阶段更新状态和证据路径。上下文压缩或换会话后，先核对状态、ledger 和未终止操作，再继续；不可因看不见前文重跑已消耗预算的任务。

本包 `AGENTS.md` 是简短入口模板，不应覆盖现有根目录指导。按实际项目作用域合并，或放在新 `R9/` 下并从该目录启动任务。完整指南应显式读取，避免自动发现的指令大小限制截断关键要求。[S17]

## 3. 固定科学合同

### 3.1 功能与性能

- 完整顶层 `sha256`，SHA224 和 SHA256 均保留。
- 保留总线/寄存器接口、全部公开输出、busy 时预装下一块、旧 digest snapshot、reset 及异常控制的实际行为。
- 外部延迟、吞吐率不变；不能通过增加计算周期换面积后仍使用原合同。
- 所有算术保持实际 32 位位向量/模加规则，不依赖无依据 don't-care。
- 冻结 reset、初态、二值/四态以及可达状态的正式证明语义。不得把有限 reset 后仿真改称任意 X/Z 或任意无 reset 状态等价。

### 3.2 工具、工艺和约束

| 条目 | 固定或需要核验的配置 |
|---|---|
| Genus | 已有 21.16-s062_1；记录真实 build/可执行文件身份 |
| Conformal | 已有 21.20-s200；归档调用含 `-xl`，实际能力仍需资格 |
| Innovus | 课程匹配版本，先记录真实版本与视图 |
| 工艺 | ASAP7 7.5t v28，LVT / TT / NLDM，沿用已核验视图 |
| 模型 | `ASAP7_28_LVT_TT_CCL_IDENTITY_NONE_R7_C1`，状态 `qualified_revised` |
| 时钟 | 1000 ps，单 primary clock |
| Setup uncertainty | 50 ps |
| Hold uncertainty | 现行 20 ps；综合阶段不据此声称完整 hold closure |
| I/O delay | max 200 ps / min 0 ps，沿用实际方向与覆盖 |
| 输出 load | 有效值 2.573e-15 F；名义值和量化来源保留 |
| 其他约束 | 现行 slew、电气限制、dont-use policy、单位与缩放 |

模型名字不能替代技术内容身份。相同 model 名字下任一 Liberty、LEF、RC、cell policy、SDC 或 producer 内容变化都要显式登记；影响比较时建立新 epoch 并重新 baseline，不能混用重复结果。

主面积指标为 source-Liberty leaf-cell area 之和，名称 `library_area`。保留完整 leaf 表及独立重算。表头/结束标记不算单元；本轮审计 MMM 表有 8307 条 cell 记录，末尾 `END_NATIVE_TABLE` 不是第 8308 个单元。

主综合可行性使用已有 setup 与电气规则：WNS>=0、TNS=0、setup violation=0、完整覆盖且适用电气规则合格。WNS=0 可以按合同判可行，但 `positive_setup_margin=false`。未知/缺失覆盖不是零违规。

Clock gating、额外 Vt、未验证宏、wrapper/SHA224/reset 裁剪、放松约束、Genus 自动 retiming 不进入主域。显式列出的 rotate16/look-ahead 状态组织候选可以研究，但必须独立证明、保持外部时序；它们不能被笼统的“没有状态变化”掩盖。

## 4. 工作分解与阶段出口

| 阶段 | 必做工作 | 出口证据 |
|---|---|---|
| D0 源码接管 | 当前 checkout、未提交工作、历史来源与课程边界核对 | source reconciliation、状态记录 |
| D1 本地实现 | adapter、内容 manifest、completion gate、rotate16 生产接入及必要负向测试 | 可运行 CLI、实际本地测试与 producer manifest |
| Q 原生资格 | 资源/工具/模型、原生 parser/proof 资格；最多两个预先固定 proof-only fixture | qualified 或明确 blocked，所有费用保留 |
| B 新 baseline | MMM/MME/HHE 各一次，选中配置再两次 | 三对照完整结果与 baseline 选择锁 |
| P 映射 pilot | 四单因素、rotate16、全组合，最多六次 | 映射多样性、路径变化、证明成本与分支决定 |
| E 有界细化 | 补小型因子表或研究获准结构与配置交互 | 完整已测域表、失败和成本 |
| C 独立确认 | 冻结 winner，三个新 winner trial 和一个新 baseline | completion gate 与保守收益 |
| I 条件物理 | 合格课程 flow 的 baseline、winner、可选候补 | 固定物理设置与实际 routed 结果或明确未完成 |
| R 交付 | 六页课程报告、展示材料、源码、图表脚本、运行说明与证据索引 | 可审阅、可重跑的最终包 |

D0/D1 是开发工作，不承诺在一小时内完成，实际投入单列。主 native owner 在 Q 开始后计时，共 8 小时。任何优化候选的原生预检都计入 27 次尝试；不得把失败候选改名为开发诊断而移出预算。

可以并行委派只读审计、RTL/软件开发、文献和报告工作；原生 EDA 统一由一个 owner 控制，最多一个任务执行。各开发分支约定互不冲突的文件职责，合并后统一验证 producer 身份。

## 5. D1 的最小实现要求

### 5.1 复用正确的底座

优先复用 R8 的 `RemoteRunner`、`ClosureBudget`、`Ledger`、`FileLock`、fresh resource/quota gate、process birth/boot identity 与 cleanup。现有路径为：

`tools/r8_trial.py` → `tools/r7_fixed_recovery.py::payload` → `tools/r7_fixed_worker.py`。

旧 payload 用同一 `rtl/` 同时做综合与 proof，不能只替换它的源码目录。新增 R9 adapter，避免对 R7/R8 module 做全局 monkey patch；需要参数化时为新版本建立明确接口与生产者身份。不能把旧 R8 owner 改名复开，也不能删掉 schema/资源检查使其误接收 R9。

### 5.2 原始 golden 与 candidate 的闭环

每次 job 必须分别携带 ordered golden sources 与 ordered candidate sources。综合 `SHA_SOURCES` 只指向 candidate；`preservation_merge.prepare_proof` 的 golden 只指向原始源，revised 绑定本次最终网表。工具前后核对全部内容 hash。

文件 aggregate identity 的序列化规则必须在 producer 中唯一实现并测试。建议按固定 source 顺序、文件名和原始字节 hash 计算规范化 manifest；不能两处分别拼接路径产生不一致身份。实验身份不应因本机绝对目录不同而改变，原始路径另存为 provenance。

最少 contract 内容：campaign/epoch/owner、golden manifest、candidate catalog、技术内容 manifest、SDC 原文件和有效语义、工具与有效配置、producer manifest、proof policy、预算与资格收据。真实值在 live preflight 后填入，未知值为未解决，不能编造 hash。

### 5.3 原生日志处理

保留 `metrics.parse_native_run` 的面积重算、约束和 endpoint coverage；对新输出作受控适配并通过资格验证。原生 tool success、parser success、形式 pass、时序可行是不同门槛。

`protocol/evidence.py` 是已审计收据的一致性消费者，不是原生日志 parser。`audit.audited=true` 必须来自真实审计路径，不能由选点器或 receipt 模板自动写成 true。

增加两个并列诊断：原始 netlist hash 用于 proof/artifact 绑定；去无关注释后的文本身份、cell histogram、关键路径和可用 datapath 摘要用于研究映射重复。不能把诊断 hash 作为形式证明或将相同 histogram 当缓存许可。

### 5.4 生命周期与状态机

推荐状态顺序为 planned → admitted → running → terminal → audited → classified。未终止操作先 reconcile；禁止同时启动另一个“替代”操作。恢复必须验证 PID/birth/boot、owner、operation 与原始收据，不用进程名模糊 kill。

原生 CLI、owner、contract 和 completion gate 的名称可由实现者按现有风格选择，但必须提供 `--help`、离线 dry-run 与真实运行明确区分。不要在尚未实现 CLI 时编造已运行命令。dry-run 不能调用 Cadence 或打开会改变状态的远程 job。

### 5.5 必须补的有意义测试

- golden 被候选替代、候选源被改、stale 最终网表、技术内容改变但 model 名相同：拒绝。
- 一份 receipt 改 run_id、换 owner/phase、复用真实 process receipt：不能算新确认。
- 总共三次 winner 但最终阶段只有一次：不能完成。
- 最终 3+1 全过但同一可比 epoch 有严格政策阻断的早期失败：不能确认收益；预登记资格负例的预期拒绝不误判成候选失败。
- HHE 缺测、未终止操作、费用未定、超 phase/owner deadline：不能给完整达标结论。
- 无 winner 的合法研究关闭可为 `complete_no_gain`，但任何 candidate gain/target-met 字段必须为 false；未预登记 HME、超一次诊断或诊断后默换分母均拒绝。
- 失败记录被从结果表删掉：ledger 对账失败。
- 正常不可行点与 tool error 分开；WNS=0 不标正余量；NaN/Inf/bool 数字拒绝。
- 一次实际 producer/input 改变使相关资格/缓存失效；未变化的历史证据保持原样。

## 6. 候选生成与局部验证

### 6.1 保留种子候选

原四个二值维度为 T1 分组、W 分组、Ch/Maj 因式分解、W indexed/decoded。生产生成器必须维持固定源 hash、spec 严格校验、输出目录不覆盖、参数/生成器/候选 manifest 和独立 golden 角色。

原 48 动作 catalog 不支持 rotate16。不要把一个状态候选伪装成既有 variant_id。为 R9.1 建立独立资格表与新的 catalog schema，保留旧 catalog，更新受影响的 selector/validator 测试。建议分开记录 `described`、`locally_checked`、`native_proof_qualified`、`admitted` 四种状态。

### 6.2 rotate16 生产接入

参考本包 `experimental/rotate16/` 的三行 diff 与可重跑脚本。生产接入必须用原始源生成，并在 manifest 标为 `full_top_sequential`；不能沿用 same-state 标签。

需要证明而非假设的关系：前 16 次窗口推进中 `Q[j]=O[(j+t) mod 16]`；t=16 后逐字相等。完整 core 的 `w_init`/`w_next` 互斥、reset、counter 回绕、busy 写和 init/next 重入均要在真实顶层语义下覆盖。

本轮原型已通过顶层 6742 cycles / 13 known answers；关系监视含 3742 次 rotation、2999 次 aligned 与 65 次 t=16 检查；错误边界负向在 cycle 568 被捕获。这些是参考回归，不是新代码修改后的自动资格。生产集成后重新运行受影响测试，并保存新 hash。

### 6.3 look-ahead queue

原 R9 的 queue 保留为较深结构分支。它可能把 W 扩展从压缩关键路径移到 W 寄存器反馈，但关系近似包含 16 步消息递推，证明较难。不能只删除无法匹配的 W 状态获得 pass。两类结构候选合计证明/调试不超过 screen phase 内 1 小时，并继续受每 trial / phase / owner 较早期限约束。

任一结构候选未能在现有 scope 下证明，保留 proof_unknown 或 proof_failed；不要添加新的不对称环境假设，也不为该点改动 PDK、时钟、reset 或外部周期。

### 6.4 立即可运行的本地命令

以下命令在种子 R9 根目录运行；输出目录必须未存在：

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 rtl_tools/generate.py --source-dir golden --spec config/candidates/all_same_state.json --output-dir work/all_same_state
python3 tools/build_catalog.py --output work/action_catalog.json
python3 tests/run_rtl_regression.py --source-dir golden --report work/rtl_regression.json
```

Icarus 不在 PATH 时使用回归脚本已经支持的 `--iverilog-bin`、`--iverilog-base`、`--vvp-bin`。Icarus 只用于本地功能检查，正式综合和证明仍用课程工具。

rotate16 原型独立运行：

```bash
python3 experimental/rotate16/run_rotate16_prototype.py --r9-root /absolute/path/to/R9 --output-dir /absolute/path/to/new_rotate16_run --iverilog-bin iverilog --vvp-bin vvp
```

这里两个 `/absolute/path/...` 是需解析的本机路径占位符，不能原样执行。运行位置是本指导包根目录；原型输出必须在 R9 源树之外。

## 7. 原生资格与形式验证政策

进入主 native owner 前完成本地实现、必要负向测试、配置冻结和远程 read-only preflight。Q 阶段最多允许两个预先固定的 proof-only 资格 fixture，例如已知原始实现正例和明确错误的负例；每个最多 900 秒，所有费用计入 Q 的 1 小时与 8 小时 owner。这些不是新候选优化试验，也不能被算作 fresh PPA 或 winner confirmation。

首次新 adapter 的 original+MMM 完整试验属于 B 阶段并占 baseline 次数。检查与归档差异是否可由当前环境和有效设置解释；不能把 adapter 漂移解释成 RTL 优化收益。

最终证明必须是完整 original golden→本次最终 mapped netlist。非原始候选仍要求 original→candidate RTL 预检；原始字节相同允许经过审计的 identity check，避免重复运行同一 RTL 对自身的工具证明。成功预检仅按 golden/candidate/proof assumptions/toolchain/producer 的完整身份键复用；首次成本保留。每个最终网表证明必须重新运行。

普通 trial 的两层证明累计最多 900 秒；Genus 最多 1800 秒；完整 trial 最多 3000 秒；cleanup 60 秒包含在该额度内。预检用完时间时，不能省略最终证明，结果应为未知/未完成。以 child、phase、owner 的最早 deadline 为准。

完整公开输出必须被覆盖，包括被工具视为常量而消去的输出。现 wrapper 有 33 个公开输出位；这不是原生 compare-point 数量。常量 `error` 输出也要有明确审计。禁止未证明 blackbox、CUT、未映射遗漏；求解器内部合法划分和已验证 state merge 按实际报告审计。

## 8. Baseline 与有界实验计划

### 8.1 Baseline

正式名字：预声明 MMM/MME/HHE 三配置中最小有效可行面积。三个字母分别为 generic/map/opt effort。HHE 有同 Genus21/SHA256/ASAP7 教程依据，但不预设优于 MME。[S05]

三配置各一试验，选中者额外两次。工具错误或未运行不能当有效不可行删除。若不能完成三对照，只能报告 best observed 和 partial；不能改用更弱分母宣称完整目标。历史 MMM=1305.08496、历史最好=1304.25390 另外报告，不加入新训练数据或 fresh repeat。

本包审计显示历史 HME 与 MME 去完整注释后的网表一致；因此默认不额外增加 HME。若要保留漂移诊断，必须在 contract 冻结前登记 optional diagnostic HME action、recipe 内容 hash 和触发条件。新 MME 与旧数据显著不符时先排查输入/模型/producer；必要 HME 诊断仅允许在 E 阶段最多一次，扣除 P/E 共用的 18 次尝试和 4 小时时间，不自动进入主优化动作域或替换三配置分母。若它揭示更优原 RTL 对照或合同漂移，则停止当前 headline 收益认定，记录 `partial_rebaseline_required`；后续必须版本化重新冻结对照，不能自动增加预算、重置 owner 或混用旧重复。

### 8.2 Pilot 与分支

baseline recipe 冻结后，默认 pilot 顺序：`bool_factored`、`t1_balanced`、`w_balanced`、`w_decoded`、`rotate16`、`all_same_state`。rotate16 需先完成本地集成；其 native 预检失败也占该次尝试。资格未就绪时记录 blocked，并可先运行 all_same_state，不能制造一个未运行的失败收据。

每点记录面积、时序、电气、证明状态、成本，以及 raw/text/histogram 身份、实际关键路径和单元结构变化。不能仅用 raw hash 判断多样性。

分支 A：同状态域有值得研究的映射差异或质量信号，补齐 baseline recipe 下 15 个非 original 组合。加 rotate16 一次与最多两次 recipe 交叉，总候选尝试仍不超过 18。若某些点失败，保留完整状态，不声称得到完整可行因子表。

这里 15 个是本阶段累计总数，已完成的 pilot 点计入其中，不重复运行；默认六点 pilot 含五个同状态点，后续只需再补十个。若 HME 诊断或其他候选尝试已占用额度，应等额减少后续补表或 recipe 交叉，未补齐部分标为 partial。

分支 B：同状态信号弱而结构路线有机会，把剩余槽用于已获准的 rotate16/look-ahead 及少量明确组合。记录每次选择理由；结构资格不能由仿真 pass 自动获得。

分支 C：未见有效信号、证明能力受限或剩余时间不足，停止扩大空间，整理实际平台/失败结果。四单因素与全组合无变化不是所有交互为零的证明，结论限定为已测域。

0.3%/0.5% 可保留为导航提示，但不是可行性或统计门槛。分支理由必须结合实际映射差异、路径与成本，不用刚好越过小数阈值替代证据。

### 8.3 预算

| Phase | 上限秒数 | 完整 trial 尝试上限 |
|---|---:|---:|
| Q qualification | 3600 | 0；另最多两个固定 proof-only fixture |
| B baseline | 5400 | 5 |
| P/E screen_and_refine | 14400 | 18 |
| C confirmation | 5400 | 4 |
| Native owner | 28800 | 27 |

保持 cadpc12、单 native job、CPU affinity 0-7、Genus 8 threads、现有 Conformal `compare -threads 1,8`。主机实际状态、license、quota、临时空间与残留操作均需 fresh 检查。不得迁移主机/提高并发/延长旧 owner 来绕过预算。

Owner 最后保留 600 秒；新 trial 至少有 1200 秒可执行余量且满足现有更严格 admission。预算按实际 wall 计，不把 eight cores x wall 当 CPU 使用量；实际 CPU 数值无法取得时写 unknown。Native stage wall 是 complete wall 的组成部分，不能二次相加。

默认不自动 retry。断网/未知终止先对账原操作。若需要改变已冻结的故障处理策略，停止本 epoch；不能在看见失败后临时放宽并继续称相同实验。所有实际费用保留。

## 9. 独立确认与 completion gate

在 C 阶段开始前保存 winner selection lock：candidate source/spec/generator、recipe、contract、producer、技术与 proof policy hash，以及选择所依据的结果集合。C 阶段不改 RTL、recipe 或流程。

执行三个新的 winner 完整 trial 和一个新的 selected-baseline 完整 trial。预检可复用合格缓存，但综合、最终网表和最终 LEC 不能用缓存替代 fresh execution。每次都需要真实 operation 与终止收据。

新增的 completion gate 必须同时确认：

1. ledger 中所有已经发出的操作都已终止/清理并对账，所有费用最终确定。
2. 无未解决的 rejected/不一致证据。
3. MMM/MME/HHE 均有完整合格的可行或不可行结果；selected baseline 的计划内重复齐全。
4. final phase 中存在 3 个新 winner 和 1 个新 baseline，全部匹配 selection lock 与同一可比 epoch。
5. 计入确认的运行具有完整 original→final proof、setup 和电气资格；未解析失败不能被删除。
6. owner/phase/trial/diagnostic 次数与截止时间均满足。
7. 原始报告、独立 area 重算与引用的 raw artifact 身份闭环。
8. selected baseline 或 locked winner 在同一可比 epoch 内，不存在按当前严格政策应阻断的 fresh nonpassing repeat；即使随后 3+1 全部通过，早期失败也不能删除、改 role 或从确认判定中忽略。

Q 阶段预先固定的 negative-control fixture 使用独立 diagnostic role。预期检测出错误是资格检查成功，不作为优化候选失败重复；其费用和原始工具结果仍保留。

最终保守收益采用最小 baseline 重复面积与最大 winner 重复面积；比较集合须预先写入 contract，默认包含同一 epoch 中所有有效、可比的新鲜 selected-baseline/winner 运行，而不是只挑表现好的那次。至少包含规定的 final confirmation。旧通用 analyzer 的一次 `target_met` 输出不能代替这个 gate。

完成状态与收益分开：`complete_target_met`、`complete_below_target`、`complete_no_gain`、`partial_budget_exhausted`、`partial_rebaseline_required`、`blocked_qualification`、`invalid_evidence`。`complete_no_gain` 只表示有界研究按预声明停止规则关闭且没有已证实改善，不能标为 winner_confirmed 或 target_met。其研究关闭门槛要求基线资格齐全、预声明停止条件成立、全部操作/费用对账且无证据冲突；不要求虚构一个 winner 再做确认，也不允许候选收益或达标声明。有候选收益主张时仍必须通过严格的 3+1 gate；确认缺失必须是 partial/unconfirmed。

## 10. 条件 Innovus 阶段

现归档未提供完整合格 place/CTS/route 脚本。先获取并审查课程参考 flow，核对实际 Liberty/LEF/techLEF/QRC、ASAP7 缩放、dont-use、工具版本、clock/reset 和报告单位。开发工作单列；不能声称安装一个开源 flow 就完成了课程 Cadence 接入。

进入物理运行需要独立 owner，最多 21600 秒、3 runs、每 run 最多 7200 秒、最后 600 秒 reserve 包含在总额内。这个预算不在主实验 8 小时里。首个运行必须是选定的 original baseline pilot；其无法合格时先报告物理资格阻塞，不能只运行 winner 获得有利对照。

固定 core/die 几何、pin placement、CTS/route 命令、placement-density 设置和实际支持的 seed。实际 utilization 是结果。记录 post-CTS propagated clock 的 setup/hold、route 后电气与适用规则检查、buffer/CTS/hold-repair cell、wirelength/congestion 和最终网表等价。

同一 view 内按同一面积口径重算，分别报告 cell、core、die。固定 core 时 cell area 下降不等于 die shrink。若综合收益被物理修复抵消，报告未保留收益；若未完成，只报告 synthesis-stage improvement。TT-only ASAP7 研究模型不能称生产多角签核。[S12,S13,S18]

## 11. 结果分析、图表和课程报告

至少围绕四个假设：H1 映射多样性；H2 固定合同下的面积改善；H3 RTL x recipe 交互；H4 固定物理流程中的保留。

从已审计 receipts/ledger 自动生成，而非手改结果表：

- `trial_results.csv`：所有尝试、配置、状态、area/timing、电气、proof、成本和证据引用。
- `baseline_and_confirmations.csv`：全部 baseline 和 final confirmation。
- `mapping_classes.csv`：原始 hash、诊断文本类、cell histogram 与解释边界。
- `cost_breakdown.csv`：开发、资格、baseline、候选、确认、物理分别列出；unknown 不填零。
- 图 1：best feasible area 对 owner elapsed；失败费用推进横轴，未知/未证明点不进入 best 曲线。
- 图 2：固定 recipe 的 RTL 因子表或已测点热图，明确未测/不可行/未知。
- 图 3：winner 对 baseline 的单元类型/尺寸面积差异和关键路径解释。
- 图 4：有实际结果时才生成 synthesis/postroute 对比。

四格归因保留 original/variant x reference/selected recipe。全部有效可比时可计算交互 `I=A11-A10-A01+A00`；若两个 recipe 相同或有缺失格，明确不适用。不能把局部方法开发阶段看过的全表作为一方免费训练信息。

Random/BO 方法比较默认关闭。只有有效域值得搜索且另有预声明预算时，冻结相同初始信息、缓存权限、seed 集、完整 owner 时间和失败成本后再比较。单设计单 seed 不足以证明通用算法优势；历史查表只能称 replay。

最终报告建议六页：问题与 R8；合同/baseline/假设；结构与证明；实验设计/成本；结果与归因；失败/局限/结论。报告目标是否达到，并解释关键电路变化。同步更新英文 proposal、README、costs、状态、展示材料和复现指令。课程具体页数与截止日重新查证，不从旧示例日程推测。

## 12. 最终交付与暂停条件

完整交付应包括源代码、固定 manifest、真实原始日志索引、全部状态与成本、结果生成脚本、报告源/PDF、课程展示材料及明确依赖说明。专有 PDK/许可证/凭据不放入仓库；公开引用不替代本地版本身份。只提交本任务文件，不把临时工具、缓存或用户无关改动纳入提交。

GitHub 可访问时按项目已有授权完成版本化工作；不可写时提供完整 patch/打包结果与确切未写回状态。没有实际 push、native pass 或 postroute 结果，就不能宣称完成相应步骤。不要向教师或其他人发消息、邮件或代提交课程材料。

只有以下情况应停止相关原生路径：访问或许可证缺失、真实资源/模型资格阻塞、未终止操作无法对账、证据无效、预算到期、固定合同无法满足。停止相关路径后继续完成不受影响的本地实现、分析和文档，并给出一个明确的恢复条件。

**最低可接受研究结局是证据完整的真实结果，包括低于目标或无改善；不允许用改变分母、放宽功能/约束、删除失败或把仿真当形式证明来制造达标。**

## 13. 首次执行与每次恢复的短清单

首次执行：读当前指令/源码/状态 → 核对种子与归档 → 建立隔离 R9 → 运行已有本地测试 → 实现 adapter/身份/completion gate → 接入 rotate16 → 更新本地验证 → 冻结 producer/contract → fresh preflight → 合法新 owner → qualification/baseline/pilot → 按分支细化 → 确认 → 条件物理 → 完整交付。

每次恢复：先读 `PROJECT_STATE.json` 和最近 `DECISIONS.md`，对账 ledger 与未终止操作，核对 owner/phase 期限与真实剩余额度，再决定下一步。不得重置 owner 时钟、重用已消费 admission 或把旧 receipt 当新执行。

来源与论证见本包 `DEEP_EVALUATION_ZH.md`、`REFERENCES.md` 和 `references.json`。本文件中的路径若以 `R9/` 开头，指目标 repo 的新项目目录；`experimental/`、`evidence/`、`source_packages/` 指本指导包。
