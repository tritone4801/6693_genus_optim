# R9.1 私有交付索引（中期，2026-10-28）

此索引用于本地整理及后续私有仓库交付。当前没有执行 commit、push、公开发布
或课程提交。`control/development/project_remote_metadata.json` 已记录仓库
`tritone4801/6693_genus_optim` 为 private，当前账户具有 push 权限；这份元数据
是已保存的读取结果，不代表本次进行了上传。

本索引快照截至 2026-10-28 23:09:15 UTC：epoch 2 两次替换 Q 和全部五次基线
已接受。MME 被选为基线，三次 MME 面积均为 1304.25390 library_area。
18 次筛选尝试全部终止，17 次有合格 PPA；E13 combo_t1_w0_b1_d1/MME 测得 1303.56864，
观测减少约 0.0525%，尚未确认，也未达 1% 目标。
E05 rotate16 的 RTL 预检整体失败，未进入综合，其约 59.098 秒费用及原始报告保留；
该快照中 winner 已锁定并进入 C，尚无 C 试验记录；随后 C01 已自动启动，实时状态见
`PROJECT_STATE.json`。最终确认、物理结果及最终报告 PDF 仍待定。
原 epoch 1 两次 Q、适配器退出码处理失败、原始日志和费用继续保留。

## 阅读入口

| 内容 | 项目内路径 | 当前用途 |
|---|---|---|
| 任务与边界 | `AGENTS.md`、`CODEX_EXECUTION_GUIDE_ZH.md`、`docs/COURSE_REQUIREMENTS.md` | 方法、预算、课程要求及未授权的课程提交边界 |
| 当前配置 | `config/r9_1_policy_epoch2.json`、`config/r9_budget_epoch2.json` | 已冻结的当前科学规则与预算 |
| 原始 epoch | `control/frozen/r9_1_epoch1/`、`control/owner_r9_1/` | 原冻结生产代码、旧 Q 结果与已关闭 owner |
| 恢复依据 | `AUTHORIZATION_R9_EPOCH2.md`、`control/recovery_epoch2/` | 明确的两次替换 Q 授权、旧成本和原绝对时钟 |
| 当前冻结依据 | `control/frozen/r9_1_epoch2/` | 原始与候选、技术、SDC、producer 的内容绑定 |
| 当前 owner | `control/owner_r9_1_epoch2/` | 继承原预算起点的新守护进程、阶段与准入账本 |
| 实际执行记录 | `results/epoch2/trials/`、`results/epoch2/lifecycle.jsonl`、`control/epoch2/trials/` | 当前每次尝试，包括失败、未知和未启动记录 |
| 原生原始证据 | `runs/remote/`、`runs/remote_control/` | 独立操作目录中的命令、过程身份、日志、网表和 proof |
| RTL 与执行实现 | `golden/`、`rtl_tools/`、`native/`、`protocol/`、`tools/`、`runtime/`、`tests/` | 可复现实现与本地验证；运行期间冻结 |
| 分析入口 | `analysis/build_results.py`、`analysis/tests/` | 只读生成 CSV、映射摘要、关键路径摘录和证据索引 |
| 当前分析快照 | `results/epoch2/analysis/20261028T230915.835754Z/` | 2 个历史 Q、2 个新 Q、5 个合格 B、17 个合格 PPA 筛选结果、1 个失败预检；C 尚无试验记录 |
| 课程报告源 | `docs/report_package/` | 可编辑稿、实际快照生成器；最终 PDF 尚未生成 |
| 已有报告稿 | `docs/report_package/prepared/20261028T230915Z_screening_r2/` | 对应 23:09 UTC 的筛选关闭快照：完整组合/交叉、E05 失败及实际机制解释；修正补充图横轴拥挤；未生成最终 PDF |
| 当前展示稿 | `docs/presentation_package/output/R9_1_Course_Presentation_interim_epoch2_r10b.pptx` | 13 页可编辑中期稿及讲稿，对应 23:09 筛选关闭快照；包括完整组合表和三配方交叉；旧版保留 |
| 展示源 | `docs/presentation_package/source/` | 文案、生成脚本、可编辑文档模型、独立讲稿 |
| Proposal | `docs/proposal_package/` | 独立课程 proposal；不替代最终报告 |
| 物理工作 | `physical/prepared/baseline_20261028_v1/`、`physical/` | 完整实现与合格五基线输入准备；尚未启动物理 owner/native |
| 映射机制说明 | `docs/OBSERVED_MECHANISMS_R9_1.md`、`docs/mechanism_data/` | 原始控制及已完成候选的实际连接、面积与关键路径解释；不是确认收益 |
| 私有交付脚本 | `docs/package_delivery.py`、`docs/publication/` | 已完成内容范围预览；实际包/ZIP 尚未创建 |

`PRIVATE_PACKAGE_INDEX.json` 提供同一交接范围的机器可读入口，未列出的位置不会
被此索引自动复制、打包或上传。原始工具/工艺库继续按课程与站点许可保持私有。

## 最终报告仍需的实际证据

- H1 映射差异：已绑定最终网表、去注释文本类别、cell histogram 和关键路径。
  文本/直方图只能描述样本差异，不能替代 LEC。
- H2 面积：新 MMM/MME/HHE 对照及两次选中基线重复已通过；17 次筛选有合格 PPA，
  E13 是该快照的微小筛选最小值。收益主张仍需同内容 epoch 的 final 3+1 和 completion gate。
- H3 RTL 与 recipe：实际运行过的交叉覆盖和结果。未运行点保留为空，不推断
  未观测交互作用或全局最优。
- H4 物理：独立 Innovus 的真实约束、工艺、阶段与结果。当前 PPA 或连接状态
  均不能代替布局布线结果。
- 费用：`aggregation_role=total` 是一次继承起点的总墙钟区间；`component`
  是其中阶段，`nested_prior_epoch` 是已包含的旧 Q 明细。不可将三类相加。
  若有未知原生/CPU 费用，合计仍为空，已知小计单独显示。

## Git 忽略项的本次整理

仓库根规则已忽略 Python 缓存、虚拟环境和 `node_modules`。R9 原有规则继续
忽略可重建的本地工具二进制、测试临时目录，以及按固定引用恢复的私有课程
checkout。本次仅增加 `docs/presentation_package/.build/`，其中是草稿、预览和
旧中间导出；当前可编辑源及所有已导出的 PPTX 均保留。

没有使用 `*.log`、`*.json`、`results/`、`runs/`、`control/` 或 `*.lock` 这样的
宽泛排除规则，避免隐藏失败记录、未知状态、原始证据或正在使用的锁/账本。
这只是包范围和忽略规则整理，不是科学审计或最终验收。

后续交付应在原生状态实际变化、owner 终止及研究结论确定后更新索引、报告和
展示稿。当前私有包可供检查，但不能称为已完成的优化研究。
