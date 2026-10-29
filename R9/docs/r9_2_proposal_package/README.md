# R9.2 proposal source package

本目录保存可编辑英文提案、PDF 生成器及已完成的 [两页修订提案](R9_2_Revised_Proposal.pdf)。Root 已用 Poppler 渲染并逐页检查，正文10pt、双栏、实际两页；来源与检查记录见 [proposal_delivery.json](proposal_delivery.json)。提案状态段明确属于提案时点，最终原生结果另由终态报告说明。preliminary_r1 草稿、原 `docs/proposal_package/`、历史提案和主冻结 producer 均保持不变。本提案不代表课程提交或教师批准。

沿用现有 R9.1 提案的题目、Shangqi Han / EECS E6693、US Letter（612 × 792 pt）、双栏、10 pt 正文、42 pt 页边距及 18 pt 栏间距，目标严格两页。课程本地要求见 [COURSE_REQUIREMENTS.md](../COURSE_REQUIREMENTS.md)：proposal 约两页，最终报告不超过六页，课堂展示，课程仓库保持 private。原早期 BO 题目 *Compute-Budget-Aware Bayesian Optimization for Timing-Constrained Logic Synthesis* 及其承诺见 [课程与原提案索引](../../../R8/research/COURSE_AND_PROPOSAL_REQUIREMENTS_ZH.md)；这里保留当前已修订题目，明确 R9.2 改为独立 RTL/recipe 研究，不沿用三优化器比较承诺。本轮只读取这些本地材料，未重新联网查阅原 Drive 文件。

旧 registry 的 HyBO 条目仅有 URL、DOI 与旧摘要，未找到本地一手原文的字节绑定，因此本轮删除其非必要论断和引用；旧 registry 与原提案保持不变。

## 生成流程

`proposal.md` 是唯一正文源；`generate_proposal.py` 沿用原生成器的版式。默认与 `--check-source` 都只读检查源稿，不创建 PDF：

```powershell
$proposalPython = 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
& $proposalPython docs/r9_2_proposal_package/generate_proposal.py --check-source
```

主任务最终先运行其 PDF 技能规定的 artifact-operation marker，随后才显式生成：

```powershell
$proposalTag = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfffffffZ')
& $proposalPython docs/r9_2_proposal_package/generate_proposal.py --render --output "docs/r9_2_proposal_package/R9_2_Revised_Proposal_$proposalTag.pdf"
```

默认目标为本目录的 `R9_2_Revised_Proposal.pdf`，现已存在；重新生成时须用 `--output` 指定新名称，不能覆盖已保存版本。生成器固定 PDF 元数据/确定性模式，检查恰好两页及关键范围语句；它不会扫描主试验、启动工具、更新结果或发送材料。`requirements-render.txt` 记录本次可用的 Python 包版本。默认嵌入 Windows Times 字体；跨环境重现时以 `--font-dir` 指向同一四个 Times 字体文件。重新生成后仍须用 Poppler 渲染两页并逐页检查版面；源稿检查通过不能代替这一步。若内容溢出，应精简正文，不缩小字号或增加第三页。

## 当前证据与历史指南

现行本地资格表绑定 `evidence/r9_2_local/rtl_regression_final.json`，其已记录 SHA256 为 `6873324fb9d2b6f3153eca53ea08848192f69471c2d9a29bf24109ef60a17348`。这些有限仿真结果不是 native proof 或 PPA：

| 每个完整顶层候选 | 指南原历史叙述 | 当前实际报告 |
|---|---:|---:|
| KAT | 23 | 23 |
| 时钟周期 | 9,124 | 9,358 |
| 显式状态采样 | 9,134 | 18,699 |
| 定向 wrapper 检查 | 272 | 528 |
| 观测模式变化（含 reset/random） | 4 | 28；另有 22 次请求模式改变 |
| 错移位负控首次 top mismatch | cycle 1193 | cycle 684 |

九个生产候选通过；四个 CSA 候选各 6,678 组算术样本，负控均先编译成功，再在 top/arithmetic 触发明确 mismatch。状态采样包含额外 bus/reset 检查点，不是独立随机样本或唯一时钟数；历史 4 次与当前 28 次模式变化的口径也不相同，不能计算覆盖提升比例。指南保留历史原文；本目录不改写它，也不把其旧“尚未启动”状态当成当前结论。新的主试验已启动，提案只陈述方法与当前边界。

## 最终实际结果如何绑定

最终报告/私人交付只从 `results/r9_2_epoch1/` 的已发布完成结果、最终 owner/费用、当前冻结合同和真实 trial 收据取得 R9.2 结论。筛选中的最小面积不能代替三次 winner 加一次 baseline 的独立确认；旧 R9.1 收益不能成为新实验结果。按真实终态写 confirmed / no-gain / partial / blocked，保留失败和全部已发生费用，开发与 native/physical 时间分列。

新物理结论另取 `physical_r9_2/final_disposition.json` 及其绑定的 contract、owner return、真实收据和原始日志。该文件不存在或仍缺实际资格时，最终报告须如实写 conditional/unqualified；旧物理失败、局部 mock 通过和只跑 baseline 都不支持 winner 比较或签核。本提案保留明确标识的提案时点，后续实际结论写入终态报告，不把活动中或后续数据改写为预先已有的提案结论。
