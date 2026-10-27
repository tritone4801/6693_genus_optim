# R7 条件 Random C 兼容计划

本文件是尚未实施的代码改动计划。形成计划时尚无 MMM_1 结果；不据此宣称五槽完成、C 可运行或发布就绪。本阶段仅形成计划，不创建 C 项目、owner、预算或 native 作业。

结论：现有 C 的随机提案、顺序、控制组、确认流程、预算和 RemoteRunner 可以复用，但不能直接消费 R7 的 raw-model/fixed 回执。应补明确的 R7 证据兼容分支，再进入已有发布返回与 R0 机制；不能只改 schema 名称或增加一个通过标志。

## 固定实施约束

- 采用 R7 已有的远程 before/after、真实执行 request/state/process 关联，以及显式 gzip 来源证据 provider。不在本地复制 PDK，不用虚拟文件或保存的 digest 代替实际远程验证。
- 不修改 qualification 绑定的 `src/genus_random/model_validation.py`、`model_candidate/predeclared_plan/evaluate_first_raw.py`，也不改已执行探针、manifest、原始日志和 receipt。当前 raw qualification 对 validator/evaluator 的完整源文件有字节绑定；修改文件会使现有资格失效。
- 不伪造 `MODEL_EXPORT_COMPLETE`、旧 v4 出口、旧 `science_binding` 或旧 `owner_binding`。新兼容代码把 R7 的实际证据转换为共同的事实返回值，原始文件保持原样。
- 保留 `qualified_revised`、未建立独立数值 RC 校准、未证明 equivalent 的范围；PLE Site size 与实际 SITE 尺寸的区别见 `model_candidate/input_binding_r7/FIELD_SEMANTICS.md`。
- 所有兼容实现应放在新的明确版本模块，旧 v3/v4 分支继续使用原规则。不得放宽未知 schema、未知输入、缺失原始证据或未结束进程的拒绝条件。

## 当前入口与精确缺口

下列行号对应本计划读取时的 R7 文件；实施前按函数名确认位置即可。

| 位置 | 已观察到的限制 | 计划中的处理 |
|---|---|---|
| `src/genus_random/model_validation.py:247`，`validate_raw_model_qualification` | 接受 raw schema，重新检查实际 B2 admission、原始 wrapper/process、before/after、load/tiny 一致性；引用必须位于传入包根内；不会处理外层 boundref 对象 | 保留代码不动。新 dispatcher 先解析并核对 receipt 的 boundref，再将原始对象及对应证据包根交给该函数；归档后仍保持原目录关系 |
| `src/genus_random/model_validation.py:666`，`validate_model_qualification` | 仅收 v3/v4；旧 probe 还要求实际 `MODEL_EXPORT_COMPLETE` | 新 dispatcher 对 raw schema 单独派发，对 v3/v4 仍调用此旧入口。不要改其白名单或填造旧出口 |
| `src/genus_random/science_validation.py:61`，`_context` | 每个 physical input 都通过本地 `_ref` 打开；新协议 revised 分支要求 v4；library_paths 依 `.lib` 后缀选取 | 增加明确的 R7 remote-evidence representation 分支。技术身份来自重新核对的实际远程输入证据；Liberty 压缩源与解压结果分开表示；RTL、脚本和本地原始输出继续逐文件绑定 |
| `src/genus_random/science_validation.py:278`、`:327`、`:425` | `_owner_evidence`、`validate_trial_evidence`、`validate_fixed_evidence` 要求旧科学回执和原始 job 内的旧绑定；R7 fixed 目前输出 `r7_fixed_trial_result_v1` | 增加独立 R7 fixed evidence consumer，以 R7 已有 admitted plan、claim、child ledger、真实 jobs、执行和报告为依据，返回共同的 trial/fixed facts；不要给历史 job 追加字段 |
| `src/genus_random/reproduce_fixed.py:179`、`:540` | `_prepare_v3`、`_bind_model_job` 要求本地完整输入闭合、技术文件解析、prepared snapshot；不能直接消费 R7 remote-source facts | 在同一既有 worker 中接入明确 provider 分支；继续调用原 admission、child supervisor、RemoteRunner、时限与清理路径，不另建随机执行器 |
| `src/genus_random/prepared_inputs.py:61`，`validate_prepared_inputs` | 现有 v4 通过本地文件重新计算技术/setup 身份 | provider 必须核对实际远程 readonly snapshot，并绑定每次执行的 before/after；不能把一次 B2 观察当成无限期输入检查 |
| `src/genus_random/advance_export.py:431`、`src/genus_random/advance_readiness.py:91` | B 发布与 R0 分别调用旧模型及 fixed 入口 | 两处使用同一个 dispatcher/fixed consumer，保证运行期、发布期、R0 接受同一种证据与相同判断规则 |
| `src/genus_random/advance_export.py:99` | status 文件必须位于实际 repair 根；自动跟随 JSON boundref，但 `model_candidate/`、`control/` 不属于默认整树收集目录 | 准备精确绑定的 repair-local assessment 和完整引用。qualification、evaluator、source docs、fixed preparation、结果及原始执行文件必须由引用可达，不依赖原工作目录隐式回退 |
| `src/genus_random/advance_export.py:224`、`:237`；`tools/closure_publish.py:62` | 祖先发布包与旧 consumer 仍要求 `technology_root` 的实际本地字节；CLI 也要求该参数 | 将同一远程证据 provider 明确贯穿当前包及实际需要的祖先技术依赖。不能传空目录占位，不能默认旧祖先已支持 provider；这是独立交付阻点 |

## 最小实现顺序

### 1. 独立模型 dispatcher

拟新增 `src/genus_random/model_qualification_dispatch.py`（名称是计划，不表示文件已存在）。提供一个统一检查入口，保留 `path_mappings`、显式包根和 deadline 参数。

raw 分支必须核对外层引用，然后调用冻结的 `validate_raw_model_qualification`。返回共同字段：`qualified/status/model_id`、两项技术/setup 身份、工具 build、source/probe 依赖及表示范围。旧分支调用旧 `validate_model_qualification`。不得从上层传入 `qualified=True` 替代重放。

修改调用方 `science_validation._context`、`advance_export.science_statuses`、`advance_readiness.audit_readiness` 的模型检查入口，避免修改 receipt-bound validator。

### 2. 远程源证据 provider

拟新增 `src/genus_random/remote_source_evidence.py`，其接口只做明确输入的核对与供给，不负责启动 owner 或 EDA。复用以下已存在的检查规则，不把代码副本变成另一套弱规则：

- `tools/r7_fixed.py:197`，`validate_observation`：检查 authenticated request/state、完整终止、CPU/进程关联、原始 deadline 和真实 before/after。
- `tools/r7_fixed.py:233`，`replay_synthesis`：由远程实际源字节产生的 Liberty/LEF 数据表独立重放本地原始面积/时序报告，并检查实际加载顺序、冻结转换策略。
- `tools/r7_fixed.py:284`，`replay_proof`：只对已经由实际解压来源证明的技术库使用远程身份；RTL、netlist、脚本及 proof 输出保持本地核对。

provider 的输入需精确指向：selected manifest、executed job、原始 request/state、execution receipt、input_before/input_after、technology_facts、gzip_derivations 和对应代码引用。必须区分远程源 `.lib.gz` 的 bytes/hash、`gzip_decompress` 转换、解压 `.lib` 的 bytes/hash/实际路径。十项技术文件的角色和顺序保持不变；不能用解压后身份替换已资格化的压缩源身份。

对未来 C trial，实际 job 在执行前绑定 science/owner identity、source manifest 和 provider representation；每次 trial 的实际远程读取仍要产生匹配 before/after。C 使用已有 supervisor，不直接调用 R7 的固定五槽循环。

### 3. R7 固定证据 consumer

拟新增 `src/genus_random/r7_fixed_evidence.py`。它接收当前 raw qualification、固定 preparation 和实际 fixed 结果列表，并重新核对各次 admitted plan、claim、child ledger、完整原始执行与报告。

输出现有消费者需要的 normalized facts：五槽顺序、独立原生过程、configuration、mapped area、setup slack/TNS/violations、LEC 状态、complete wall、baseline admission、repeatability 和 fixed completeness。所有事实指回原始 R7 证据；不能把 R7 receipt 重写为从未执行过的旧 scientific receipt。

资格条件保持原有定义：前三次 MMM 均有效、可行、LEC 通过，面积跨度/中位数不超过 0.1%，slack 跨度不超过 5 ps；HHH/HME 需要完整有效观察和 LEC，不能把合法的 PPA infeasible 误报为缺少证据，也不能把 invalid 或 LEC 失败当作 infeasible。必须保留全部已消耗槽及未结束的 admission。

### 4. 接到既有 C 与发布入口

保留 `src/genus_random/random_v2.py:52/104` 的 `run_phase/run_campaign`、既有 `next_random_action` 和预算。只接入步骤 1–3 的明确 representation/provider；不更改种子、proposal prefix、fresh controls、确认规则或失败消耗。

为实际 B 交付准备共同消费者可读的 software/resource/model/fixed assessment、science context、physical contract、readiness claims 与完整依赖。需在切换工作目录后的本地重放中验证 provider 不读取本地 PDK、不回退到原工作目录，并明确支持真实祖先包所需技术依赖。

`src/genus_random/advance_handoff.py:286` 的 `publish_and_continue` 仍是条件入口；`:108` 的 `start_child_readiness` 必须观察真实 publisher 返回及 B 已封闭状态。不得绕过内存 capability，不得将 fixed summary 当作 publisher-return 凭据。

## 条件 C 的真实输入依赖

| 依赖 | 当前性质 |
|---|---|
| R7 raw qualification 及完整 load/tiny 原始证据 | 已有独立 schema；兼容桥必须重放，不能改名 |
| 五个 fixed 槽、MMM repeatability、所有完整 netlist 的 LEC | 本计划形成时尚无 MMM_1 结果；未来按真实结果判断 |
| immutable baseline、proposal lock、functional 正/反例、父转换策略 | 引用现有真实资料；不得把历史 PPA 作为新模型测量 |
| C budget | B 的 `repair/native_20261026_r7/binding.json` 已绑定 `taskpack/config/random_budget.json`；这不等于已建立 C |
| science context、physical contract、prepared environment、remote-source provider evidence、deployment/resource | 必须由实际当前输入建立；仅有最小部署回执不足以满足旧完整 worker |
| B 发布 transport/commit/exchange、实际 publisher 返回、R0 resource 和 readiness 结果 | 必须在真实 B 完成以后形成，不能预填 |
| child spec | 需包含新 project/budget root、frozen envelope/binding、required claims、child inputs、science context、plan、environment、resource context、retained growth、software status、output 和 pointer；仅形成文件不启动它 |

## 实施后的最小验证范围

仅针对兼容行为与实际结果做必要验证，不开展广泛审计：

1. 新 dispatcher 对真实 R7 raw evidence 得到与原检查一致的事实；v3/v4 原有行为保持不变；未知 schema 仍拒绝。
2. provider 对来源篡改、缺 after、gzip source/decoded 互换、加载次序变化、错误 model/setup、晚到产物、未结束进程均拒绝。
3. fixed consumer 只接受真实 admission 对应的完整槽；重复过程、删除失败、错槽、伪添 science 字段都不能建立 fixed completeness。
4. 新 C job 的 source/science/owner 绑定可在本地准备阶段检查；该检查不创建 owner、remote input 或 EDA。
5. 归档重放及 R0 消费路径使用同一 provider，不需要本地 PDK；祖先依赖若尚不能消费，报告具体缺口，不能声称整个 C 已就绪。

只有真实模型、固定基线和相应兼容依赖全部成立，才能通过原有 B 发布返回进入条件 C。当前计划本身不授权或触发该步骤。
