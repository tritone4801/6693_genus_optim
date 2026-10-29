# R9.1 实际结果表生成说明

入口为 `analysis/build_results.py`。脚本只读取已有证据并在新的目录写派生表，不发起 SSH、EDA、资源准入、重试或 owner。

```powershell
D:\PICO\.venv\Scripts\python.exe analysis/build_results.py --output results/analysis/snapshot_001
```

WSL 可使用同一命令的 `python3` 版本。默认 owner 为 `control/owner_r9_1`，contract 从其实际 `binding.json` 解析；可用 `--owner`、`--contract` 显式指定。省略 `--output` 时生成带 UTC 时间的新目录。已有目录不会覆盖。`--plots` 在 matplotlib 可用且存在合格可行点时生成 `best_feasible_area.png`，没有点就不画虚构曲线。

## 四张表

- `trial_results.csv`：合并 `results/trials/*.json`、`control/trials/*`、生命周期 ledger、实际 owner 的 `native_admitted/native_terminal` 和待确认标记。以显式 operation identity 合并，不靠后缀猜测。未启动、拒绝、待确认、没有正常收据的尝试仍占一行。原始测量可保留在无效行中，但只有 `accepted_receipt=true` 且 `classification=valid_feasible` 的行能进入最佳面积曲线。
- `baseline_and_confirmations.csv`：全部 baseline 角色和 confirmation phase 的行，包括失败和缺失结果；不只保留成功重复。
- `mapping_classes.csv`：已验证保留文件的原始网表 SHA、去完整注释后的文本 SHA、按单元类型计数和 source-Liberty 面积汇总。保留字符串内的注释字符；去掉注释遗留空行和行尾空白。文本类与直方图类只作映射诊断，不能证明功能或连线等价。类号仅对该快照稳定。资格 RTL fixture 不被当作 mapped netlist。
- `cost_breakdown.csv`：开发、资格、baseline、candidate、confirmation、physical 分列。原生阶段费用是嵌套子项，不与完整 phase wall 再相加。资格包括 Q_resources 和 Q_proof。阶段终止后的 `charged_s` 来自真实 owner ledger，含已记录的阶段间开销；运行阶段的最终 wall 为空。

数值空白表示未知或不适用，绝不补零。只有证据明确记录了零，才会写 `0`。`known_*_subtotal_s` 是已有数据的小计；只要同组任一尝试费用未知，对应总费用仍为空。`observed_partial_wall_s` 不是最终成本。开发结束时间或完整费用未明确记录时不以当前时间、native 开始时间或最近文件修改时间代替；物理费用只读取独立的 `results/physical/cost.json`，不能从综合估算。

## 证据和解释边界

`evidence_index.json` 保留本快照读取的来源、内容身份、错误和已发布的 completion 结果。它本身不是 completion authority。每个正常收据仍经既有收据、artifact、原生进程阶段、生命周期和实际 owner admission 检查；无 contract、synthetic、损坏或身份冲突会保留行并标为无效，不会进入优化曲线。

存在绑定的 `critical_path` artifact 时，表中保留其来源与前 80 行、最多 16000 字符的原文摘录；没有真实报告不补路径解释。该摘录用于报告分析，不改变时序判定。面积曲线横轴使用真实 owner start 到该 trial full end 的差值，失败和等待时间自然推进横轴；不把 native 子阶段耗时拼接成更短时间轴。

运行中生成的是逐文件只读快照，可能刚好遇到后续追加或尚未落盘的末行；这些情况列入 warnings，不能据此宣称完成。研究结论必须引用实际 `protocol/completion.py` 的终态结果。单张表、一次可行结果、文本类相等或一条曲线均不能替代规定的 qualification、重复与最终 3+1 gate。

离线回归：`python3 -m unittest discover -s analysis/tests -v`。其中所有构造记录仅在临时目录，synthetic 永不成为真实研究结果。
