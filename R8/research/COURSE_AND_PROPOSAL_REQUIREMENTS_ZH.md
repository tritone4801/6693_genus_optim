# 课程要求、项目承诺与 R8 范围

资料读取日期：2026-10-26。来源为连接的 Google Drive `6693_NOTE` 与 `6693_PROJECT`；只读取得可检索文本。本文整理要求，不判定运行结果。

## 直接课程要求

| 来源 | 要求或边界 | 对交付的影响 |
|---|---|---|
| [L02 logistics](https://drive.google.com/file/d/1pvgucBo1j-SwoZp54YEJKrp-RPrUAUQf/view)，课件页 14 | 最终报告不超过 6 页，采用会议论文风格；另作课堂展示；项目文件/数据链接为可选项。 | 准备精简正式报告和展示材料；完整数据可放附件。 |
| 同上，页 5、7 | 最终报告及展示约占 35%；课程 GitHub 仓库必须设为 private。 | 不公开发布课程代码。评分权重不代表精确评分细则。 |
| [L03 project ideas](https://drive.google.com/file/d/1eUntwwQMWp8-z9qhHFsdCCLwpvcsGYgx/view)，页 25–28 | 提案约 2 页，含问题、动机、方法、相关资料、commit/stretch、结果/交付、资源/风险、时间表；应记录未达成 stretch 的经验。 | 正文应清楚区分完成内容与未运行内容。 |
| 同上，页 4、6–8 | Genus/Innovus/ASAP7 是可用参考流程；设计调参和计算资源感知是项目方向。LEC 是流程增强例子。 | 不能将课件例子解释为所有项目必须完成 Innovus、LEC 或某个搜索算法。当前工程自己的 LEC 门槛另行保留。 |

这些课件没有给出可直接采用的最终提交日期；L03 的早期日程明确会调整。不能将旧示例时间当成本轮期限。课件中的连接工具示例也不替代本项目现行 MobaXterm 连接要求。

## 两份提案的实际承诺

[原始 E6693_Project_Proposal.pdf](https://drive.google.com/file/d/12Y_3OGounL9MwyDi3YuvMZV7KhY8Esss/view)（Drive 修改日期 2026-10-15）与 [Project_Proposal.pdf](https://drive.google.com/file/d/1r0aQABkIYVcmjYT_86Ao1VLc5Fx8rma6/view)（2026-10-17）都以 **Compute-Budget-Aware Bayesian Optimization for Timing-Constrained Logic Synthesis** 为题。后一份仍保留三种方法，没有将项目改为仅 Random。

两份提案的共同承诺是：固定 RTL、库和时序约束，以满足时序约束下的最小映射面积为目标；实现可重复自动化、Random、标准 BO 和运行时间感知 BO；在相同搜索空间、初始观测、核数、工具和累计预算下比较。主图应呈现随累计计算时间变化的最佳可行面积，并报告首次可行时间、可行率、运行数、耗时及失败/超时；不能只比较 trial 数。错误、不可行和被截断运行须保留。第二 benchmark、早期预测和选择性的 Innovus 验证是 stretch。最终交付包括报告、代码、图和展示，不能预设 BO 一定优于 Random。上述为提案承诺，不代表已经得到新的教师批准或新增课程统一要求。

## R8 的明确定位

按本轮协调方案，R8 先完成单个 SHA256 benchmark、seed 11 的 Random / GP-EI / GP-EI 除以预测平均耗时三方法试验；三者各自重新运行相同 MMM/HHH warm-start，使用同一 36 个候选和固定设计/模型。计划每方法搜索工作窗口 5400 秒，另保留 300 秒尾部，确认运行单列 3900 秒额度；实际开始、结束、用量和是否运行以最终运行记录为准。

这一范围覆盖提案中的三种方法和等预算流程，报告应称为 **单种子探索性试验**。它不等于原先计划的三种子 Random C，也不足以支持跨种子统计优势或普遍算法优越性。R7 的固定配置结果与模型资格可以作为前置工程证据；不能无成本地作为 R8 方法的历史训练样本。R8 前置 HME 补跑与方法自身 warm-start 的费用也应区分。

只完成 HME 与三种子 Random 时，仍缺标准 BO、运行时间感知 BO 和三方法比较；因此本轮扩展到三方法是与提案一致的方向。单 benchmark 是提案允许的首轮范围，第二 benchmark 仍属 stretch。

## 课件支持的实施方法

[L05 hands-on](https://drive.google.com/file/d/1Q-BKp_Y9CcDjzNlEIRK2x3W-t4NFaJLz/view)，页 6–10、15、18–19，支持按实际版本查命令/属性文档，用 Python 包装器控制参数扫描、每 trial 独立目录，并保留日志、网表、SDC、报告和可读指标；这是 DA1 的工程指导，可借用于项目，并非新增最终报告评分门槛。课件的课程源路径与外部仓库说明不能自动替换已经固定的 R7/R8 输入。

最终报告的面积统一写 `library_area`；当前没有可靠单位证据时不写 µm²，也不从文件名推断换算。逻辑综合、PLE 模型资格、LEC、布局布线和硅后验证是不同结论，不能互相替代。这里的限制来自当前实验范围和证据边界，不是课件追加的流程要求。

