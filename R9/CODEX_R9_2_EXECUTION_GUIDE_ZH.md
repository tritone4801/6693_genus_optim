# SHA224/SHA256 R9.2：Codex 改进与执行指南

## 1. 当前结论与任务

R9.2 的代码改进和本地验证已完成。主攻方向是**不改变存储状态和周期行为的整轮加法结构，以及 wrapper 读回/写入译码**。这是基于已完成 R9.1 实验的有界新研究，目标仍为同一课程工具链、工艺和 1 ns 约束下的 1% 面积改善，3% 为扩展目标。

当前证据只能支持“9 个登记候选通过本地 RTL 回归”。Conformal、Genus、Innovus 在 R9.2 中均未运行；没有新的已确认面积收益。不要把 Python 单元测试、Icarus 仿真、候选目录生成或 readiness=true 写成原生等价证明或 PPA 成功。

用户已授权继续重构和改进，课程要求的工具链与工艺保持不变。可自主完成源码核对、必要修复和通过现有准入条件的有界实验；无需为常规可逆操作反复确认。实际访问、许可或自动审批阻断必须保留并解释，不得修改准入规则来绕过。

## 2. 来源与迁移

本版本以已取得的 `SHA256_R9_1_PROJECT_20261029_R2.zip` 为基础，原始 ZIP SHA256 为：

```text
9d5413b370879631d9256490e311f873fb4775b942230e4a55ebc03900d21355
```

用户给出的仓库为 <https://github.com/tritone4801/6693_genus_optim>。本轮连接返回 404，因此没有核实其最新 HEAD，也没有执行远端提交或 push。交付包中的补丁/overlay 由 R2 源快照产生；应用到真正仓库前，先检查受影响文件的旧 hash。出现差异时做逐项合并，保留用户新增工作，不用整个目录覆盖最新项目。

保留 `project/R9`、`project/R8`、`project/baseline/R7` 布局。新代码位于 R9；R8 和 R7 仍提供已冻结的课程 flow、模型元数据和历史验证依赖。PDK 数据、许可证、Cadence 安装不随本次小型改进包分发。代码包内的模拟二进制来自本地 Icarus，用于证据重放，不能当作 Cadence 网表。

原 `PROJECT_STATE.json` 保持 `complete_below_target` 和旧 owner 关闭事实。R9.2 的当前状态写入 `PROJECT_STATE_R9_2.json`。旧结果仍属于旧实验，不计入新实验的 baseline 或 confirmation。

## 3. 为什么选这两类问题

历史终态记录显示，R9.1 的可比 baseline 为 1304.25390 library_area，winner 为 1303.56864，确认改善约 0.0525404%。原有同状态组合空间已经实际评估，继续扩大四个旧二元开关的枚举缺乏新机制。

上一轮原始网表/Liberty 分解得到：DFF 面积约占 52.49%，wrapper 组合逻辑约占 9.37%，core（含 K）的组合逻辑约占 38.14%。若其他部分不变，仅通过 core 组合逻辑达到全设计 1%–3%，约需该局部缩小 2.62%–7.87%。这是面积比例推导，不是预测。wrapper 单独达到全设计 1% 则约需自身组合逻辑缩小 10.67%，因此它适合作为补充路线。

整轮改写利用 SHA-256 的模 2^32 加法结构，把共享 T1 的 sum/carry 对保留到 a/e 输出端。它覆盖的逻辑范围大于仅改变一个 `+` 表达式括号。wrapper 方案则明确探索地址译码和多路选择表示，同时保留完整总线行为。

Cadence 官方说明 Genus 本身具有算术/CSA、逻辑和时序感知面积优化能力。因此显式 CSA 可能被重新归一化，也可能因扇出、最终 carry propagation 或 1 ns 约束而变差；必须用课程原生结果判断。学术参数调优工作支持“有限预算、多样候选、按真实反馈分配”的方法，并不保证本项目能复现论文的百分比。[S1][S3]

## 4. 已实现的候选

全部 native 搜索候选均保留原始 W 状态、完整 sha256 wrapper、SHA224/SHA256、reset、busy preload、digest snapshot、延迟和吞吐语义。新增算术变量是组合信号，不是额外时序级。

| 候选 ID | 作用 | 本地验证 |
|---|---|---|
| `original` | 独立原始四文件；强 baseline 的候选域入口 | 通过 |
| `combo_t1_w0_b1_d1` | 精确保留 R9.1 最佳 RTL 变换，重新测量作为参考 | 通过 |
| `round_csa_t1` | T1 五操作数压缩，共享 sum/carry 对 | 通过 |
| `round_csa_fused` | 共享 T1 压缩结果直接参与 a/e 各自输出压缩 | 通过 |
| `wrapper_flat` | 完整 flat case 与固定 digest slice | 通过 |
| `wrapper_banked` | bank 译码与分组读回选择 | 通过 |
| `wrapper_onehot` | 显式 one-hot 读回及共享 block 写入译码 | 通过 |
| `round_fused_wrapper_banked` | 预登记跨机制组合 | 通过 |
| `round_fused_wrapper_onehot` | 预登记跨机制组合 | 通过 |

实现位于 `rtl_tools/r9_2_transforms.py`，通过 `rtl_tools/generate.py` 接入。生成器严格检查原始四文件 hash、源锚点、规格和输出文件集合，并将新增变换模块 hash 写入 manifest。`round_impl != native` 与旧 `t1_add=balanced` 组合被明确拒绝，避免两个机制改写同一表达式。保留两个新选项为 native 时，original 仍逐字节等于 golden。

具体语义见 `docs/R9_2_RTL_MECHANISMS.md`。不得为了让某个候选“通过”而改变黄金源或削减 wrapper 功能。

## 5. 搜索规则与 baseline

动作域为 9 个 RTL × MMM/MME/HHE 三个 recipe，共 27 个名义组合；名义组合不等于 27 个不同映射电路。E 阶段最多 18 次，不承诺跑满整个笛卡尔积。

B 阶段先对 original 各运行 MMM、MME、HHE 一次。从合格可行原始实现中选最小面积 recipe，并额外运行两次同 recipe baseline。历史 MME 结果不替代这五次新观察，也不允许选较差 baseline 来增大百分比。

E 阶段优先顺序为：

1. `combo_t1_w0_b1_d1`。
2. `round_csa_t1`。
3. `wrapper_flat`。
4. `round_csa_fused`。
5. `wrapper_banked`。
6. `wrapper_onehot`。
7. `round_fused_wrapper_banked`。
8. `round_fused_wrapper_onehot`。

前六个是完成最小研究范围的主 pilot；第七、第八个为预登记交互探针，通常保留，不要求其父候选单独先获益，但仍受硬时间限制。任何失败都计入已尝试 E 槽，不自动重试，也不删除记录。

八次初探完成后，仅对 `valid_feasible` 且面积小于选中 baseline 最小重复值的候选做其他 recipe 扩展。按已观察收益/完整墙钟进行确定性排序，每个机制类别最多四次扩展，同一动作不重复。网表 hash 或 cell histogram 变化、面积恶化、unknown、timeout、不可行本身不能触发扩展。

selector 重放每一步先前 E 决策，确保只使用当时可见的信息。普通无收益/域耗尽可以结束研究；资格缺失、身份不一致等阻断不能被包装成正常 no-gain 完成。六个 pilot 尚未完整执行而预算耗尽，记录 partial；六个已完整且扩展余量不足时，可以按冻结规则锁定已有候选并转入 C，或关闭有界无收益研究。

保留原有 C 阶段：三次新 winner + 一次新 baseline。最终改善仍使用全部可比新鲜 baseline 的最小面积与全部可比 winner 的最大面积：

```text
gain = (min(all comparable baseline areas) - max(all comparable winner areas))
       / min(all comparable baseline areas)
```

1%/3% 门槛、严格失败阻断、完整原始顶层→候选预检、原始顶层→最终网表新鲜证明均不放宽。搜索中小幅正向信号只用于选点，不构成确认收益或统计置信结论。

## 6. 本地验证与证据

当前权威本地报告为 `evidence/r9_2_local/rtl_regression_final.json`，SHA256：

```text
eafb0717fbfa881481233499daeb0ca167bbc572255086d51cecc01342407495
```

当前聚焦的软件回归共 **262 项通过，0 failures、0 errors、0 skipped**，涵盖新机制、资格消费、搜索、原生准入边界、冻结接入、完成重放与分析路由。记录位于 `evidence/r9_2_local/software_validation_final.json`；它不是整个历史 runtime 的所有测试，也不代表原生工具运行。

9/9 候选通过；每个完整顶层测试包括 23 次 KAT、9,124 时钟周期、9,134 次状态采样、6 个精确 reset 边界、4 次模式重入、272 次定向 wrapper 检查及随机总线激励。四个含 CSA 的候选各通过 6,678 组实际生成 RTL 的任意操作数组合采样，其中 6,000 组为固定种子随机样本。

错误进位位移变异体成功编译后，在完整顶层 cycle 1193 和算术 sample 1 分别触发明确 mismatch，两个退出码均为 1。编译失败、超时或工具不可用不能计为成功检出。

资格消费者 `tools/build_r9_2_catalog.py` 重算规格、生成源、manifest、测试源、编译源、原始日志及模拟产物身份，检查实际退出码和覆盖情况，并拒绝 `native_proof_qualified=true`。证据在其他路径搬迁后也能按记录的 `workspace_root` 重放，原报告字节无需重写。

先运行只读复核：

```bash
cd /path/to/project/R9
python3 tools/check_r9_2_readiness.py
python3 -m unittest discover -s tests -p 'test_r9_2_*.py' -v
```

正常结果是 `local_code_ready=true`、`native_execution_ready=false`。后者是实际尚未完成的原生条件，不是软件检查失败。

需要更改生成器、候选或测试资产时，先重新运行仿真到**新目录**：

```bash
python3 tests/run_r9_2_regression.py \
  --source-dir golden --spec-dir config/r9_2_candidates \
  --report evidence/r9_2_local/rtl_regression_new.json \
  --build-dir work/r9_2_regression_new \
  --iverilog-bin iverilog --vvp-bin vvp --include-structural-local

python3 tools/build_r9_2_catalog.py \
  --report evidence/r9_2_local/rtl_regression_new.json \
  --qualification-output config/candidate_qualifications_r9_2_new.json \
  --output config/action_catalog_r9_2_new.json
```

随后在未启动新 owner 的开发版本中明确更新对应文件绑定，并重新运行 readiness。不要改写既有报告、已冻结合同或已开始 owner 的 producer。Icarus 仅用于本地验证，正式工具链仍为课程 Cadence flow。

## 7. 顺序变换的边界

rotate16 和 queue 另通过本地有限轨迹诊断，覆盖 W 状态关系、独立进度计数、n=64 回绕、reset/reload 和完整顶层可观察行为。这不能消除历史 Conformal NONEQ，也不能自动取得结构变换的原生资格。

本版本 `structural_lane.enabled=false`，结构候选未列入 9 个生产候选。`verification/r9_2/structural_proof_obligations.json` 明确十项原生证明义务。后续若推进，应实现并验证真正的完整状态关系证明路径，解释所有 a/e/W 失败点，保留全部状态和公开输出；不能增加单边假设、删除失败点、加入未证明 cut 或 blackbox。未核实的 Conformal 命令不写入生产 flow。

## 8. 原生实验准备与固定资源

所有新控制进程，包括 keeper 所在终端，先执行：

```bash
export R9_EXECUTION_PROFILE=r9_2
```

新 protocol 为 `SHA256_ASAP7_R9_2_EPOCH1_20261029`；新 owner 为 `control/owner_r9_2_epoch1`；结果在 `results/r9_2_epoch1`。默认 profile 仍为历史 r9_1，显式选择可以避免误操作旧实验。

资源计划保留单个 native job、8 个 Genus 线程、CPU 0–7；8 小时总 owner，Q 1 小时、B 1.5 小时、E 4 小时、C 1.5 小时及已有收尾预留。B/E/C 上限为 5/18/4，共 27 次；新 Q 正/负 fixture 各一次，不继承 R9.1 的 recovery clock。失败、超时、非确定准入均保留计次/成本语义。

上一轮主机资源观察可用于制定预算，不能替代当前空闲内存、quota、许可证、CPU affinity、共享锁、活跃作业等新鲜检查。必须通过既有资源准入与固定用户/主机验证；不得为了并行数量把 16 逻辑线程当成 16 独立物理核。

在现有可用的课程 SSH/WSL 控制环境中，建立新的本地观察目录，并从旧完整 managed-roots 清单继承所有历史根，仅增加新根，不删除旧根来规避未完成作业检测：

```bash
python3 - <<'PY'
import json
from pathlib import Path
import sys
sys.path.insert(0, 'tools')
from r9_config import NATIVE_ROOT, MANAGED_ROOTS
old = Path('control/development/managed_roots_epoch2.json')
roots = json.loads(old.read_text())
if NATIVE_ROOT not in roots:
    roots.append(NATIVE_ROOT)
MANAGED_ROOTS.parent.mkdir(parents=True, exist_ok=True)
with MANAGED_ROOTS.open('x') as out:
    json.dump(roots, out, indent=2)
    out.write('\n')
PY

python3 tools/r9_prepare_context.py --observe \
  --managed-roots control/r9_2_development/managed_roots.json \
  --output control/r9_2_development/prestart.json

python3 tools/r9_environment_observe.py \
  --output control/r9_2_development/environment.json
```

这些输出必须来自真实远端观察，不能从历史 JSON 改时间戳生成。既有目录已经存在时，核对其身份并使用新的观察文件；不要覆盖未知历史内容。冻结观察时效目前为一小时，实际运行仍会再次做动态资源准入。

## 9. 冻结、启动与确认

在源码、本地资格、预算、真实输入及工具版本核对完成后：

```bash
python3 tools/r9_freeze.py \
  --freeze control/frozen/r9_2_epoch1 \
  --environment control/r9_2_development/environment.json \
  --campaign-id sha256_r9_2_20261029 --epoch-id r9_2_epoch1 --owner-id R9_2_EPOCH1 \
  --selected config/native_inputs/selected_inputs.json \
  --preparation config/native_inputs/preparation.json

python3 tools/r9_owner.py prepare --contract control/frozen/r9_2_epoch1/contract.json
python3 tools/r9_stage_package.py config/deployment_mappings.json
```

然后在**另一个同样设置 r9_2 profile 的持久在线控制终端**中启动一次 keeper，保留其 PID/birth/boot/绝对截止记录：

```bash
python3 tools/r9_owner.py keeper
```

主控制终端执行：

```bash
python3 tools/r9_run_campaign.py \
  --contract control/frozen/r9_2_epoch1/contract.json --dry-run

python3 tools/r9_run_campaign.py \
  --contract control/frozen/r9_2_epoch1/contract.json
```

controller 负责有界 Q_resources setup、正/负证明 fixture、B/E/C、选择 sidecar、真实收据消费和完成门槛。不额外手动启动重复候选。发生 interruption、pending、reconcile、proof fail、准入拒绝时，先处理同一 operation 的真实状态；不得换 run ID、owner 或 epoch 来重置预算。

`finalize_closed()` 已修复 JSON 的 tuple/list 往返比较问题：仅统一序列表示，面积、时间、身份或其他值发生变化仍会拒绝重放。该修复不修改旧完成结果，也不重开任何 owner。

## 10. 结果与停止条件

完成后仍使用现有 raw receipt、Liberty leaf-area 重算、时序/电气检查和原始顶层→最终网表证明。新分析路由支持没有 recovery lineage 的 R9.2，并从 `PROJECT_STATE_R9_2.json` 读取状态：

```bash
python3 analysis/build_results.py --output results/r9_2_epoch1/analysis/final_snapshot --plots
```

必须保留所有候选、失败、实际成本、跨 recipe 结果和 confirmation；报告按当前新 epoch 单独统计。额外展示相对旧 incumbent 的变化时，明确它是本轮重测的参考候选，正式目标分母仍是最强合格原始 baseline。

允许的实际结论包括达到目标、已确认但低于目标、有界无收益、预算/证明/资源能力限制。未测候选不能被写成“均无收益”，局部仿真不能被写成“LEC pass”，综合面积不能被写成布线后面积。

Innovus 路线保留为条件后续：先用真实匹配版本修复和验证课程 flow 的导入/SDC 接口，再运行 baseline；只有取得真实合格结果后才比较 winner。旧物理导入失败不改变本轮综合目标，也没有因新增代码而被自动解决。本次未改课程工艺、单元库、约束或正式工具链。

## 11. 实现索引

| 位置 | 用途 |
|---|---|
| `rtl_tools/r9_2_transforms.py` / `config/r9_2_candidates/` | 新候选及严格生成 |
| `tools/r9_2_policy.py` / `config/r9_2_search_policy.json` | 确定性机制搜索、历史前缀重放 |
| `tools/build_r9_2_catalog.py` | 消费当前完整仿真证据，建立资格与动作目录 |
| `tests/run_r9_2_regression.py` / 新 bench / `verification/r9_2/` | 顶层、状态、算术、关系及负向控制 |
| `tools/check_r9_2_readiness.py` | 只读本地准备检查，不授予 native 权限 |
| `tools/r9_config.py` / `config/r9_2_budget.json` | 新 profile、owner、结果路径与固定预算 |
| `tools/r9_campaign.py` / `r9_freeze.py` / `r9_run_campaign.py` | 原生 controller 集成及新冻结身份 |
| `analysis/build_results.py` | 新实验统计，避免历史结果混入 |
| `PROJECT_STATE_R9_2.json` | 当前真实阶段、完成项与待执行项 |

## 12. 参考依据

- **[S1]** Cadence, [Under the Hood of Genus](https://community.cadence.com/cadence_blogs_8/b/breakfast-bytes/posts/under-the-hood-of-genus)：解释自动算术/逻辑优化及物理信息的重要性。用于界定显式 RTL 改写的机会和限制。
- **[S2]** NIST, [FIPS PUB 180-4, Secure Hash Standard](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf)：SHA224/SHA256 算法、模加法与消息调度语义。
- **[S3]** Xie et al., [FIST, ASP-DAC 2020](https://research.nvidia.com/sites/default/files/publications/ASPDAC20_FIST_Final.pdf)：有限原生评估预算下的结构化参数探索；不把论文结果作为本项目收益预测。
- 项目一手依据：未改写的 `PROJECT_STATE.json`、R2 中 `results/epoch2/completion.json`、原始 trial/Liberty/LEC 记录，以及上一轮根因分析。当前实现依据：本指南列出的源文件、当前完整本地 RTL 报告和软件验证报告。
