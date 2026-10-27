# 方法与技术的一手来源

读取日期：2026-10-26。以下是外部方法依据，不是本轮运行结果。当前工具选项仍以实际安装版本和冻结流程为准。

| 来源 | 可支持的说明 | 不应推导的结论 |
|---|---|---|
| Bergstra、Bengio，JMLR 2012，[Random Search for Hyper-Parameter Optimization](https://jmlr.org/papers/v13/bergstra12a.html) | Random 是评价自适应搜索的合理基线；该文研究机器学习超参数。 | 不能把原文在神经网络中的优势直接当成 SHA256/Genus 的结果。 |
| Snoek、Larochelle、Adams，NeurIPS 2012，[Practical Bayesian Optimization of Machine Learning Algorithms](https://proceedings.neurips.cc/paper/2012/file/05311655a15b75fab86956663e1819cd-Paper.pdf)，§2.2、§3.2 | 给出 GP 的 EI；研究使用运行时间模型的 acquisition。 | 固定核参数的小型 GP 不等于论文的超参数积分/MCMC 实现；EI/E[T] 也不等于原文的 EI×E[1/T]。 |
| Gelbart、Snoek、Adams 2014，[Bayesian Optimization with Unknown Constraints](https://arxiv.org/pdf/1403.5607)，§2、§3.1–3.2 | 独立模型假设下使用 EI×P(约束满足)；没有可行目标时先搜索可行区域。 | 预测概率不等于实测可行性；项目若采用简化规则，必须说明其不同。 |
| Ma、Yu、Yu 2019，[CAD Tool Design Space Exploration via Bayesian Optimization](https://arxiv.org/abs/1912.06460) | GP 代理可用于昂贵 CAD 参数探索；论文案例是 64-bit prefix adder。 | 不能将其结果移植为当前 SHA256 的改进率。 |
| Ziegler 等，DATE 2016，[SynTunSys 原作者页面](https://research.ibm.com/publications/a-synthesis-parameter-tuning-system-for-autonomous-design-space-exploration) | 自动提交、分析结果和选择下一点组成综合调参系统。 | IBM z13 的结果不等于 Genus/ASAP7 本轮结果。 |
| Clark 等 2016，[课程保存的 ASAP7 原始论文](https://drive.google.com/file/d/1iO8ZJ2vutz6PQ9zgQ4-n123mHkx6IBXm/view)；[ASAP7 维护仓库](https://github.com/The-OpenROAD-Project/asap7/blob/main/README.md) | ASAP7 是学术预测工艺；仓库区分 PDK 与 7.5-track cell library，并给出应引用的论文。 | 不能声称实际 foundry/silicon sign-off；上游版本或文件名不能证明当前模型的单位换算。 |

## EI 和耗时除法的准确命名

对于最小化目标，令最佳实测可行值为 \(f_*\)、GP 均值与标准差为 \(\mu,\sigma\)。\(z=(f_*-\mu)/\sigma\)，\(EI=(f_*-\mu)\Phi(z)+\sigma\phi(z)\)；\(\sigma=0\) 时取极限 \(\max(f_*-\mu,0)\)。来源为 Snoek 等 §2.2。

R8 提案使用 \(EI_{feasible}/\max(E[T],\epsilon)\) 的实用变体。Snoek 等 §3.2 在目标与耗时独立假设下采用期望逆耗时。两者不能互称：若 \(\log T\sim N(\mu_T,\sigma_T^2)\)，则 \(E[T]=e^{\mu_T+\sigma_T^2/2}\)，而 \(E[1/T]=e^{-\mu_T+\sigma_T^2/2}\)；\(e^{\mu_T}\) 是中位数。这个区分来自概率计算，不是额外实验结论。

实际报告应列明：编码、核函数、固定超参数、噪声/jitter、归一化、并列值处理、零方差限制、耗时预测定义、正数下界、尚无可行样本时的选择规则。若只使用已可行样本的 EI 而没有约束概率模型，就应按真实实现命名；不能仅因最终筛选 WNS 而称其为完整 constrained-EI。

## 建议冻结的可行性与失败规则

这是研究实施建议，最终以运行前冻结配置为准：

- 实测 incumbent 只可来自输出有效、固定时序条件满足且本工程 LEC 要求通过的运行。预测 WNS 或可行概率只影响选点，不授予实测资格。
- 两个 BO 使用相同可行性处理；无可行 incumbent 时使用明确的确定性 fallback 或可行性搜索，不虚构面积目标。
- 成功但时序不可行的面积、WNS 可作为相应模型的真实观测；无有效输出的失败不应填零面积或伪造负 WNS。失败可以更新单独的有效性模型，或只记账并排除于数值回归，须明示。
- timeout 的实际消耗仍计入预算。它是完成耗时的截断/删失观测，不应无说明地当成一次完整运行的耗时。若简化模型排除这类样本，应保留在费用与失败表。
- 若 WNS 报告将所有非负裕量截成 0，零值只支持按该报告门槛判定，不能说明有正裕量，也不宜当作完整 slack 分布。
- 固定核和有限 36 点空间便于复现，但属于有明确假设的简化 BO 基线。一次 seed 11 运行不能估计跨种子方差。

