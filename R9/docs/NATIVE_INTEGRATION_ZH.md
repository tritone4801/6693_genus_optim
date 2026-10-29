# R9 原生流程接入说明

状态：软件与计划已准备；本包没有 native 启动器，也不包含 PDK、Cadence 二进制、许可证或 SSH 凭据。不能把 `config/budget_plan.json` 当作已经签发的远程执行 admission。

## 1. 在现有工程中建立新版本

取得最新 `tritone4801/6693_genus_optim` checkout 后先记录 HEAD、dirty/untracked 改动，与本包声明的归档 commit `ec6725e39dbabb1a3001ed3b541b8bfd24ee6950` 比较。当前包只独立核对了归档 bytes/SHA；不宣称该 commit 等于当前 GitHub HEAD。将本包加入新 `R9/`，保留 `R8/`、`baseline/R7/` 和历史 owner/ledger 原字节。

优先沿用已有 `RemoteRunner`、`ClosureBudget`、`Ledger`、`FileLock`、fresh resource/quota gate、进程 birth/boot identity 和 cleanup；不要新装 scheduler、迁移服务器或取消已有资源约束。新 R9 owner/protocol 应合法登记，不复开 R8 owner，不删除策略检查来获得执行能力。

## 2. 两套 RTL 绑定

R8 关键路径是 `tools/r8_trial.py` → `tools/r7_fixed_recovery.py::payload` → `tools/r7_fixed_worker.py`。旧 payload 将同一 `rtl/` 同时用于综合和 proof。R9 新 job 必须有相互独立的字段：

```json
{
  "schema": "r9_native_job_v1",
  "golden_sources": "immutable original four sources with hashes",
  "candidate_sources": "generated four sources with hashes",
  "candidate_manifest": "verified generator manifest",
  "recipe": "exact recipe plus effective readbacks",
  "technology_binding": "freshly reconciled existing qualified model",
  "constraints_binding": "exact frozen SDC and semantic coverage",
  "owner_admission": "new single-use R9 admission"
}
```

这是结构示意，不是可执行 job 示例；字符串位置必须替换为真实的绑定对象，不能复制为已通过凭证。

综合 `SHA_SOURCES` 只指向 candidate。调用 `preservation_merge.prepare_proof` 时 `golden_sources` 只指向原始源，`netlist` 绑定 candidate 对应的最终网表。工具前后都要核对原始源、候选源、recipe、SDC、技术输入和网表 hash。不得把候选功能收据复制为原 golden 收据，也不得将 candidate→candidate-netlist 证明伪装为 original→candidate-netlist。

现有 `flow/synthesize.tcl` 支持显式 `SHA_SOURCES`，可复用同状态/single-clock 流程；新 worker 要保持 exact ordered sources、before/after input hashes 和技术内容对齐。任何修改脚本产生新 producer identity，必须实际 qualification，不能声称仍与旧 producer 字节相同。

## 3. 最小接入验收

先运行新 adapter 的 original RTL + MMM，并与同环境原流程对照：leaf area、完整 timing coverage、原生 report/parser 结果和 Conformal scope 应可解释。第一轮兼容性运行可作为 baseline MMM，不额外给免费 trial。若对照不一致，先定位 adapter/模型差异，不解释为优化收益。

同状态 RTL 先做 original→candidate RTL 的形式预检，失败或不确定不进入可行集。完整 trial 必须取得 original→final netlist 证明。队列变体先核对 Conformal XL 与 state mapping 能力；不得只匹配同名 W 寄存器，也不得删掉无法比较的状态来获得 pass。

归档中的 Conformal 命令已使用 `-xl`，但具体变体能否在预算内完成仍需实际测量。`proof_unknown`、缺模型和真反例应分类；不得将其写作“工具已证明等价”。本地 Icarus 的已知答案与差分回归只负责早期发现错误。

Trial 从原始 RTL→候选 RTL 预检开始计时、计次；失败预检同样占用 27 次上限中的一次。预检与原始 RTL→最终网表 LEC 共用 900 秒累计 proof 额度，全部费用纳入 3000 秒 complete-trial 及所在 phase/owner。成功预检仅可按 golden、candidate、assumptions、tool/producer 完整 hash 键复用；首次费用保留在首个 trial，复用只计实际核查开销，最终网表 LEC 每次重新执行。方法比较时缓存权限和初始费用也必须一致。

## 4. 原生指标与证据适配

现有 `metrics.parse_native_run` 的面积逐 cell 核算、SDC/model identity 和 endpoint coverage 值得复用。R9 的 `protocol/evidence.py` 是独立审计后收据的第二层一致性检查，**不是原生日志 parser，也不独立证明 audit 字段为真**。只有生产者完整落盘、原生解析器核查、inputs 与收据闭环之后才可输出其输入 JSONL。

真实 evidence contract 在 live preflight 后冻结：原始源 aggregate SHA、有效 SDC hash、model id、toolchain id、每个 recipe hash 与每个 candidate source hash。`protocol/example_contract.json` 与 `protocol/example_receipts.jsonl` 里的 synthetic 合同/结果不能复制成真实结果。未知 native 字段保持未解析，并阻止正式评分。

通用 evidence analyzer 的 `required_repeat_count=3` 是最少重复观测要求，不是 R9 campaign 完成条件。Native owner 还必须单独核实最终阶段的三个新 winner trial 和一个新 baseline trial，以及 phase 归属和全部实际费用；不能直接将 analyzer 的 `target_status` 当成整个 R9 已完成。

现有 single-clock parser 拒绝 generated clocks；首轮所有候选保持原 clock/reset。未来 ICG 分支需要新时钟覆盖与资格，不是将 parser 的拒绝条件删除。修改 cell policy 或技术视图后，baseline 和 candidates 全部在同一新 policy 下重测。

## 5. Innovus 接入

当前归档未带完整 Innovus place/CTS/route 脚本。首先取得课程参考 flow，在原 RTL 强 baseline 上验证匹配 Liberty/LEF/techLEF/QRC、4x 视图、floorplan/I/O/route 层和 clock/reset 假设。记录 post-CTS propagated-clock setup/hold、clock-gating checks（如适用）、routing/DRC 状态及最终网表证明。

所有对照使用同一固定 floorplan/utilization 和命令设置，计入 CTS、buffer 和 hold repair cells。保持同一 area 单位，另列 core/die 面积。只有通过该流程的结果才能写为物理保留收益；TT 单角结果不能称生产多角签核。

## 6. 当前外部依赖

本次 GitHub connector 对目标仓库 metadata/file 均返回 404；当前执行环境未发现现有 SSH profile 或 known-hosts。已转为核验用户已有 Drive 实现归档，并完成不依赖服务器的改动。下一次 native 执行需在可用的既有 MobaXterm/SSH/课程工作环境中接入本包；不能在本环境伪造启动、cadpc live 资源测量或新 PPA。

本说明不要求再次授权本轮已授权的重构。缺失的是可用运行环境与 adapter 的实际校验，不是用户意图。
