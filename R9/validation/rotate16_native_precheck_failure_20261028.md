# rotate16 native precheck failure — E05

`r9_8e264167d86f_E_05` / `rotate16` / `MME` 未通过冻结的原始 RTL→候选 RTL 证明门槛；未进入 Genus，没有综合面积或时序结果。保留 receipt 的 `execution_status=tool_error`、`native.proof_precheck.status=fail` 和 worker 的 `precheck_failed` / `mismatch`，不更改分类或成本。

原始费用：完整 trial **59.09753632545471 s**，其中 Conformal precheck **14.80996519899054 s**，Genus **0 s**。Conformal 21.20-s200 退出码 **16**；日志已到 `SHA_LEC_PROOF_COMPLETE`，最终 `FAIL:NONEQ`，不是超时或未完成比较。最终综合网表证明 `not_run`。

## 原始比较结果

| 比较类别 | EQ | NON_EQ |
|---|---:|---:|
| 顶层 PO（read_data[31:0]、error） | 33 | 0 |
| DFF 主比较表 | 1235 | 576 |
| 额外 sequential-merge 比较 | 2 | 0 |
| verification 汇总 | 1270 | 576 |

Aborted=0，Uncompared=0。逐项读取原始 `report_compare_data` 后，576 个失败点精确归为：

| 内部 Golden/Revised 同名配对 | 失败位数 |
|---|---:|
| `/core/w_mem_inst/w_mem_reg[0..15][31..0]` | 512 |
| `/core/a_reg_reg[31..0]` | 32 |
| `/core/e_reg_reg[31..0]` | 32 |

原生报告将这些内部配对标为 `Non-equivalent (reachable)`；该事实保留。报告没有给出可据以判定顶层输入序列、reset 历史及外部输出偏差的完整时间轨迹。本说明没有生成或重构反例。

## 状态关系与结论边界

原始 proof.do 读取四份 original golden RTL 和绑定的 `candidate_full.v`，顶层均为 `sha256`，使用 `SHA256_FLAT_FULL_TOP_V1`。脚本保留 native phase/state mapping、`-noseq_constant -nodelete_unreachable -nocut`、`add_compared_points -all`，未加入 reset 约束、初态强制、用户 cut 或输出忽略。binding 的 `prepared_not_executed` 是准备阶段字段；执行结论来自实际 stage、worker 和日志。

源代码表明：golden 在前 16 轮从 `w_mem[w_ctr_reg]` 读出且不移动 W 存储；rotate16 从 `w_mem[0]` 读出，并在每次 `next` 将首字循环移到尾端。对共同 block 初始化后的正常前 16 次 round advance，预期关系为 `R[i] = G[(i+t) mod 16]`（t 为已消耗的初始字数），而非每个槽位 `R[i] = G[i]`。完成 16 次循环移位后排列重新对齐，随后两侧均移位并插入 `w_new`。这是源代码导出的**局部关系解释**，不是对任意输入/reset 历史、自由初态或所有可达顶层状态的新证明。

日志实际保留同名 W 状态配对；因此这次结果与所需的循环状态对应关系未被该证明建立相一致。a/e 的下一态包含 `t1`，而 `t1` 直接包含 `w_data`；其另外 64 位内部失败也与 W 状态关系问题相容，不能单凭这些数据断言它们必然只是映射伪差异。要区分映射障碍与真实外部功能差异仍需当前证据之外的完整顺序证明或实际顶层反例；本次冻结试验没有建立这些额外证据。

33 个 PO 的 EQ 只能作为现有内部映射下的条件性局部比较结果。内部 compare-point 义务失败使完整等价证明无法闭合；不能据此宣布 full-top sequential 等价成功。反过来，内部同名配对失败也不能直接改写为“已证实 RTL 外部行为错误”。本路线在当前冻结证明策略下**未获准进入综合**，这就是可报告的结论。

## 必要源引用

所有路径相对 R9，原始身份见同目录 `rotate16_native_precheck_failure_20261028.refs.json`。

- `results/epoch2/trials/r9_8e264167d86f_E_05.json`：原始阶段、失败状态、候选身份和完整成本。
- `runs/remote/r9_8e264167d86f_E_05_trial/precheck/binding.json`：original/candidate 来源、dofile、工具和证明语义。
- 同 operation 的 `precheck/proof.do:8–12,33–39,54–62`：实际 proof 输入与全部比较点策略。
- 同 operation 的 `precheck.stdout.log:290–303,10090–10144`：实际比较计数和完成标记；`5051–5057,5691–5697,5967–5973,10055–10061`：内部失败样例。
- 同 operation 的 `golden/sha256_w_mem.v:150–155,207–246` 与 `candidate/sha256_w_mem.v:150–155,207–246`：读索引、初始化、循环移位和插入逻辑。
- 同 operation 的 `golden/sha256_core.v:337,422,426`：`w_data→t1→a_new/e_new` 数据依赖。

仅保存此说明和引用；未修改冻结 RTL、proof policy、比较点、receipt 或成本，未新增测试、重试或启动 native 作业。

## Report paragraph (62 words)

The rotate16 candidate failed the frozen RTL precheck: Conformal reported 576 non-equivalent internal state bits (512 W-memory, 32 a, and 32 e). Although all 33 primary outputs compared equivalent, these conditional results do not establish full-top sequential equivalence while internal obligations fail. This evidence does not establish an external behavioral counterexample. Synthesis was not run; the failed attempt retained its 59.098-second cost.
