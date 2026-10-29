# SHA224/SHA256 R9.1 项目指令

这是供合并到实际项目作用域的入口模板。保留用户已有指令和未提交工作。完整任务见 `CODEX_EXECUTION_GUIDE_ZH.md`，研究依据见 `DEEP_EVALUATION_ZH.md`；位置改变时更新相对链接。

## 目标与当前状态

- 完成真实、可复现的 RTL/综合配置协同优化研究。目标是相对预声明原 RTL baseline 降低 1% library_area，3% 为 stretch。
- 保留课程 Cadence 工具链和 ASAP7 工艺，完整 sha256 顶层、SHA224/256、接口、reset、外部延迟/吞吐率、1ns 和原有效约束。
- 种子包最初只有本地生成器/选点器/收据消费者。当前实现及真实终态以 `PROJECT_STATE.json`、completion、owner return 和最终交付索引为准；不得混淆 prepared、executed 与 qualified。
- 用户已授权项目范围重构。常规实现、检查、修复和已满足实际环境/准入条件的有界执行持续推进，不反复询问是否继续。系统/服务权限、许可证与资源规则继续适用。

## 执行顺序

1. 读当前 repo 指令、状态、课程要求和未提交改动；核对来源，建立隔离的 R9 工作。
2. 实现 golden/candidate 独立绑定的 adapter、内容身份、生命周期与机器化 completion gate，先完成有意义的本地负向测试。
3. 将 rotate16 原型按 full-top sequential 候选接入生产生成器并回归；保留 look-ahead 为有界扩展。
4. 冻结 producer/contract，fresh preflight，建立合法新 owner；不要复开或改名旧 owner。
5. 新测 original MMM/MME/HHE，各一次，选中者再两次。
6. 先四单因素、rotate16 和全组合 pilot，再决定补齐小因子表或集中结构路线。48 个名义动作不代表 48 种不同电路。
7. 冻结 winner，final phase 新跑 winner 三次和 baseline 一次；通过 completion gate 才可宣布目标。
8. 可用且合格时执行独立有界 Innovus；最终交付完整代码、证据、报告及课程展示材料。

## 不可破坏的证据要求

- 固定 original golden 与 candidate 始终独立。最终证明必须 original→最终网表。
- 非原始候选需 RTL 预检；成功预检可按完整身份复用，最终网表 LEC 每次重跑。字节相同的原 RTL 可用身份核验完成预检。
- 不新增不对称 reset/初态/case 假设，不用未证明 cut/blackbox、漏状态或 candidate 当 golden 取得 pass。state merge 按真实证明义务审计。
- simulation、formal、PPA、postroute 是不同结果。原 47 软件测试/24 RTL 组合与新增 rotate16 参考测试分开记录。
- 保留 raw hash 作身份，诊断网表重复用文本/结构摘要和 cell histogram；不能据此替代 LEC。
- 记录全部错误、未知、超时、不可行、未完成和费用，不删失败。synthetic fixture 永不进入真实实验。
- model/tool 名字不够，必须绑定技术、SDC、producer、proof policy、owner/phase/operation 的真实内容与执行收据。

## 预算和资源

- 开发时间单列，不把实现 adapter 或建 Innovus flow 承诺为一小时工作。
- 主 native owner 最多 8h；Q/B/E/C=1h/1.5h/4h/1.5h；B/E/C 最多 5/18/4，共27次尝试，失败预检也计次。
- Q 另最多两个预先固定 proof-only 资格fixture，每个<=900s，费用仍在Q/owner内；不得用此绕过候选计数。
- Genus<=1800s，两层proof累计<=900s，完整trial<=3000s，cleanup60s包含；owner最后600s保留。
- cadpc12，CPU0-7，Genus8，Conformal现有线程设置，单native job，保留fresh资源/quota检查，无自动retry。
- 未终止操作先reconcile；不能重置时钟、重用admission或模糊kill。
- Innovus另最多6h/3runs，先baseline；不得把这些小时说成已经执行。

## 完成与沟通

- 每阶段更新 `PROJECT_STATE.json`、`DECISIONS.md`、ledger和证据引用；恢复会话先核对它们。
- 汇报实际完成、发现、阻塞及下一步。真实访问阻塞时继续不受影响的本地工作，并准确说明缺失环境。
- completion gate核实final-phase3winner+1baseline、全部原生状态/费用/身份/约束后再计算保守收益。
- 同身份可比epoch中的早期失败按严格政策阻断确认；后续3+1通过不能抹去失败。无winner时可按预声明研究关闭门槛记录complete_no_gain，但不能声明确认收益。
- HME只可作为冻结前登记的可选E阶段诊断，最多一次且扣18槽；发现更优原RTL或合同漂移须停止收益认定并版本化重建对照，不自动扩预算或重置owner。
- 完成研究不要求结果必须达到1%；达不到则报告真实边界。不能放宽分母、功能或时序制造达标。
- 未实际运行/推送/完成物理流就不能声称已完成。不要代发邮件、联系教师或提交课程材料。


## R9.2 active worktree scope

This isolated worktree follows CODEX_R9_2_EXECUTION_GUIDE_ZH.md for the user-requested continuation. Preserve historical PROJECT_STATE.json, frozen contracts, owners and results. Update PROJECT_STATE_R9_2.json for new work, and explicitly select R9_EXECUTION_PROFILE=r9_2 in every new controller/keeper. Default r9_1 remains historical. Guide assertions of completed source/tests are unverified until reproduced here; no current R9.2 overlay was supplied. New implementation and evidence are required. Do not change producer or qualification assets after a new owner starts.
