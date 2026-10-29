# R9.2 导航与保存证据复现说明

本文说明如何读取、移植和重放 **已有 R9.2 证据**，以及从一个明确的
analysis snapshot 生成报告和演示稿。它不启动 SSH、EDA、native campaign、
freeze 或 owner，也不宣布当前试验已经结束。当前执行状态以
[`PROJECT_STATE_R9_2.json`](../PROJECT_STATE_R9_2.json)、实际 owner/试验收据和
published completion 为准；本页不是状态指针或完成判定器。

独立工作树为 `D:\Cadence_projects\6693_genus_optim_R9_2\R9`，对应 WSL 路径
`/mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9`。原
`D:\Cadence_projects\6693_genus_optim` 和历史 R9.1 文档、owner、收据、合同保持原样。
交付副本若采用 `project/R9` 布局，应保留相邻 `project/R8` 和
`project/baseline/R7`，并从副本自己的 `project/R9` 运行本地重放入口。

## 先读哪些文件

| 目的 | 相对 R9 的实际入口 |
| --- | --- |
| R9.2 方法与用户授权 | `CODEX_R9_2_EXECUTION_GUIDE_ZH.md`、`AUTHORIZATION_R9_2.md` |
| 实现概览、当前状态 | `README_R9_2.md`、`PROJECT_STATE_R9_2.json` |
| 固定合同与路由 | `control/frozen/r9_2_epoch1/contract.json`、`tools/r9_config.py` |
| 主预算、执行/搜索策略 | `config/r9_2_budget.json`、`config/r9_2_policy_epoch1.json`、`config/r9_2_search_policy.json` |
| 九种 RTL、27 个名义动作 | `config/r9_2_candidates/`、`config/action_catalog_r9_2.json` |
| RTL 机制及有限检查边界 | `docs/R9_2_RTL_MECHANISMS.md`、`evidence/r9_2_local/rtl_regression_final.json` |
| 实际主 owner | `control/owner_r9_2_epoch1/` |
| 试验与全生命周期 | `results/r9_2_epoch1/trials/`、`results/r9_2_epoch1/lifecycle.jsonl` |
| 单次本地控制、选择 sidecar | `control/r9_2_epoch1/trials/`、`control/r9_2_epoch1/selections/` |
| 实际 remote operation 返回材料 | `runs/remote_control/` |
| 明确版本的派生数据 | `results/r9_2_epoch1/analysis/` |
| 独立物理实现与最终 disposition | `physical_r9_2/`；终态时读取实际 `final_disposition.json` |
| 报告、PPT 与课程要求 | `docs/r9_2_report_package/README.md`、`docs/r9_2_presentation_package/README.md`、`docs/COURSE_REQUIREMENTS.md` |

不存在的终态文件表示尚未具备该材料，不能用历史文件、零值或手写收据补齐。
`PROJECT_STATE.json`、`results/epoch2/`、`physical/` 和旧 private index 属于
R9.1 历史域，不是 R9.2 的新 baseline、确认或物理结果。

## Profile、环境和原始字节

每个调用当前路由的进程都必须明确设置 `R9_EXECUTION_PROFILE=r9_2`。
未设置时默认仍为已关闭的历史 `r9_1`；切换 profile 不会创建或恢复 owner。
R9.2 主协议为 `SHA256_ASAP7_R9_2_EPOCH1_20261029`，owner ID 为
`R9_2_EPOCH1`，epoch 为 `r9_2_epoch1`。

以下示例在 PowerShell 中从 **实际 R9 目录**运行。`$Python`、`$Node` 是本机
已存在的 bundled runtime；移植到别的机器时选择该机器实际安装的解释器，
不要把安装位置写回原合同或收据。每次会生成新的 UTC 输出名；脚本也会拒绝
覆盖既有文件/目录。所有示例都是接口说明，本文没有执行这些重放或 authoring
任务，也没有因此产生新资格或完成结论。

```powershell
Set-Location -LiteralPath 'D:/Cadence_projects/6693_genus_optim_R9_2/R9'
$env:R9_EXECUTION_PROFILE = 'r9_2'
$Python = 'C:/Users/15031/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$Node = 'C:/Users/15031/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe'
$R9Root = (Get-Location).Path
$Tag = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssfffffffZ')
$Contract = (Resolve-Path -LiteralPath 'control/frozen/r9_2_epoch1/contract.json').Path
```

若使用现有 WSL 本地环境，同样先 `export R9_EXECUTION_PROFILE=r9_2`；脚本的
参数名称不变。新 native 执行另需 Columbia 访问、用户交互的 MobaXterm SSH
入口、Cadence Genus/Conformal/Innovus 及相应许可、授权 ASAP7 PDK/Liberty/LEF、
实际 tool/model 路径和新的合法预算/准入。本页没有该类启动命令。虚拟机或
WSL 可用、MobaXterm 窗口打开、本地重放通过，都不证明远程工具或许可健康。
凭据、MFA、私钥及受限 PDK/tool payload 不属于交付包。

仓库根 `.gitattributes` 的 `R9/** -text` 和 R9 内 `.gitattributes` 的
`* -text` 保留冻结输入、原始日志和收据字节，避免 Windows/WSL/Git 换行转换。
不要对这些材料执行换行规范化、`git add --renormalize`、JSON 重排或全局
绝对路径替换。路径是原始来源的一部分，不应为了让副本“看起来本地化”而
改写；报表 resolver 仅映射已绑定的原工作目录并重新检查原始 byte/hash。

## 只重放保存的本地资格材料

严格消费者的实际入口是 `tools/build_r9_2_catalog.py`，没有名为 `--strict`
的参数。它读取保存的 specs、generated RTL、manifest、bench、独立 KAT/
arithmetic driver、工具版本 probe、编译 argv、仿真产物和 raw logs，重新
核对身份和检测结果。它不重新调用 Icarus、Conformal、Genus 或远程主机。

```powershell
$Replay = Join-Path $R9Root "work/replay/r9_2_$Tag"
if (Test-Path -LiteralPath $Replay) { throw 'Choose a new replay version.' }
& $Python -B tools/build_r9_2_catalog.py `
  --report evidence/r9_2_local/rtl_regression_final.json `
  --qualification-output (Join-Path $Replay 'local_qualification.json') `
  --output (Join-Path $Replay 'action_catalog.json')
if ($LASTEXITCODE -ne 0) { throw 'Saved local qualification replay failed; retain its failure.' }
```

新结果写入 `work/replay/`，**不覆盖**被冻结主合同绑定的
`config/candidate_qualifications_r9_2.json` 或 `config/action_catalog_r9_2.json`。
保留 `evidence/r9_2_local/rtl_regression_final.json` 所引用的完整
`work/r9_2_regression_20261029_r4/`，包括 `.vvp` 和原始 compile/simulation
材料；只有顶层 JSON 不能完成严格重放。缺文件或 bytes 变化必须失败，不能
删掉检查、重写引用、伪造版本 probe 或把编译失败当作负控检测成功。

保存的有限本地结果为九种 production candidates 各 **9358 cycles、23 KAT、
528 directed wrapper checks**；四种 CSA candidates 各 **6678 arithmetic
samples**。原始 wrong-carry 负控在实际编译/仿真中触发 top/arithmetic mismatch。
这些计数是有限仿真证据，不是四态形式等价、native admission、Genus PPA 或
物理资格。`native_proof_qualified=false` 与 `admitted=false` 必须保留。
Rotate16/queue 的可选诊断不属于 production lane。

若另行需要重新运行有限仿真，入口是 `tests/run_r9_2_regression.py`，必填
`--report`、`--build-dir`，可指定 `--iverilog-bin`、`--vvp-bin`、
`--iverilog-base`；报告和 build 目录都应使用新的 work 版本。它需要真实
Icarus/vvp 安装，不能用保存日志代替新执行。本文不执行该仿真，也不重新生成
冻结资格表或主 producer。

## 从副本生成新的 analysis snapshot

复制目录仅用于 saved-evidence 重放。原 `keeper_identity.json`、boot/PID/
start ticks、UTC/monotonic deadline、ledger、operation ID 和收据必须原样保存；
副本不拥有原进程，也不能从已有 owner 的 `prepare`/`keeper`/controller 命令
获得新时间。不要为未知 operation 改名重试、删除 pending 标记或补写 terminal。
移植重放不能重新打开已关闭或已存在的主/物理 owner。

下面显式指定当前 owner、合同和一个**新**输出目录。既可导出活动时的 draft，
也可导出真实终态；导出动作本身不发布 completion。不要自动选择文件名排序
的“latest”，也不要覆盖某个历史 snapshot。

```powershell
$Analysis = Join-Path $R9Root "results/r9_2_epoch1/analysis/LOCAL_REPLAY_$Tag"
if (Test-Path -LiteralPath $Analysis) { throw 'Choose a new analysis version.' }
& $Python -B analysis/build_results.py `
  --root $R9Root `
  --owner (Join-Path $R9Root 'control/owner_r9_2_epoch1') `
  --contract $Contract `
  --output $Analysis
if ($LASTEXITCODE -ne 0) { throw 'Snapshot construction failed; do not promote it.' }
```

输出为四个完整 CSV 和 `evidence_index.json`；存在实际物理投影时还会绑定
`physical_results.json`。schema 名称中保留的 `r9_1_*` 是兼容实现标签，不能
据此改写 schema；实际 epoch、current routes、合同和 owner 才决定其域。
`evidence_lookup.receipt_paths_rewritten=false` 明确表示原始引用未被改写。
报告必须检查 warnings、原始 source bindings、pending 和 owner ledger 状态。

失败、timeout、proof unknown、valid-infeasible、未启动与 pending 保持不同。
数值空白是 unknown/not-applicable，不是零。Owner wall 只计一次，phase 是
component，native/CPU 是嵌套披露；独立物理 owner 和开发时间另列。已知小计
不能冒充完整总成本。重放成功也不是一次新 baseline、repeat 或测得的改进。

## 同一明确 snapshot 到课程报告与 PPT

继续使用上节实际赋值的 `$Analysis`、`$Contract`、`$Tag`，不要换成别的 epoch
或一个较有利的 snapshot。准备报告只写新目录，不渲染 PDF：

```powershell
$Course = Join-Path $R9Root "docs/r9_2_report_package/prepared/local_replay_$Tag"
& $Python -B docs/r9_2_report_package/course_report.py prepare `
  --snapshot $Analysis --contract $Contract --output-dir $Course --plots
if ($LASTEXITCODE -ne 0) { throw 'Course preparation failed.' }
```

`--plots` 需要 Matplotlib，可省略以只准备文字/表格。输出的 editable
`course.md`、完整 model、原始 CSV/index/contract 副本和准备收据共同保留全部
尝试及费用。九种变体 × MMM/MME/HHE 的覆盖不是旧 16-cell factorial；旧
incumbent 仅作为 fresh remeasurement reference，不能替代 strongest fresh
original baseline。只有 published completion 与全部可比证据一致时，才允许
`(min B - max W) / min B` 的最终确认；发现期最小值不是该统计量。

实际 PDF/PPT authoring 应在对应技能要求的 artifact-operation marker 之后
由 root 有意执行。以下是**终态材料齐备后**的实际接口，不应在活动 campaign
期间作为 final 执行：

```powershell
& $Python -B docs/r9_2_report_package/course_report.py render `
  --prepared $Course --output (Join-Path $Course 'course_report.pdf')
if ($LASTEXITCODE -ne 0) { throw 'PDF rendering or content/page checks failed.' }

$Revision = "local_replay_$Tag"
& $Node docs/r9_2_presentation_package/source/build_deck.mjs `
  --snapshot $Analysis --contract $Contract --revision $Revision --final
if ($LASTEXITCODE -ne 0) { throw 'Final deck build failed.' }
```

PDF 使用双栏、10pt、最多六页，需 ReportLab/PyPDF/Pillow；PPT 使用 bundled
Node、Python、artifact-tool 和 presentation skill helpers。需要逐页/逐张 PNG
视觉检查，成功导出不等于视觉检查通过。PPT 输出为
`docs/r9_2_presentation_package/output/R9_2_Course_Presentation_<revision>.pptx`，
每个 revision 的 editable sources、notes、authoring sources 和 build 收据也
单独保留。已有 revision、PDF 或 prepared 目录不会被覆盖。

报告默认拒绝未闭合主 owner；PPT `--final` 还要求 published result、最终成本、
有效 ledger、零 pending，以及已绑定物理 scope 的 terminal disposition。
需要预览时 PDF 只能明确使用 `--draft`，PPT 不带 `--final`；它们仍是 draft，
不能据此写 final index。No-gain、below-target、blocked/partial 的科学结论在
实际执行和成本闭合后也可以忠实报告；final 标签不等于目标达到或物理成功。

只导出 PPT 的 JSON content、暂不 authoring 时，可使用以下独立本地入口：

```powershell
& $Python -B docs/r9_2_presentation_package/source/derive_content.py `
  --snapshot $Analysis --contract $Contract `
  --output (Join-Path $Replay 'deck_content_preview.json')
if ($LASTEXITCODE -ne 0) { throw 'Saved slide-content derivation failed.' }
```

该入口使用 exclusive output；不写 `--final` 时不作终态声明。更完整的研究
Markdown/figure package 可用 `docs/r9_2_report_package/build_report.py`，其参数
为 `--snapshot`、`--contract`、`--output-dir` 和可选 `--no-plots`。

## 真正 settled 后才作最终索引、包和 private push

最终 index/package/private push 必须等待主 keeper **和 controller 的实际 tool
session 都返回**，记录各自真实 session ID、terminal 和 exit code，不能假定 0。
主 ledger 的 admitted operations 必须均有真实 terminal，phase 不再 active，
owner wall/成本闭合，无 pending 或 unresolved operation，且实际 completion
owner 与 published decision 已保存。物理任务若运行，独立 owner 也要闭合，
原始 attempt/cost/disposition settled；若未运行，应有诚实的 terminal not-run
理由，不能用历史 R9.1 physical disposition 代替。

终态后先生成并审阅新的实际 snapshot，再制作/检查报告、PPT，最后把这些
明确版本写入新的 R9.2 index。历史 index 保持原域。以下打包入口有相应门禁，
目标必须是 source repository 外同父目录的**新 sibling**：

```powershell
$Repository = Split-Path -Parent $R9Root
$Delivery = Join-Path (Split-Path -Parent $Repository) "SHA256_R9_2_PROJECT_$Tag"
& $Python -B docs/package_delivery_r9_2.py `
  --create $Delivery `
  --physical-disposition (Join-Path $R9Root 'physical_r9_2/final_disposition.json') `
  --main-exec-returns (Join-Path $R9Root 'control/r9_2_development/main_exec_returns.json') `
  --zip
if ($LASTEXITCODE -ne 0) { throw 'Package is not complete; preserve any incomplete destination.' }
```

目标包或 ZIP 已存在时必须使用新的版本；中途失败的目录也保留，不能把它
改名伪装成完整交付。`PACKAGE_CONTENTS.json` 说明实际复制范围、排除项和外部
依赖；复制/压缩成功不是 scientific completion 或新资格。私有仓库 push 是
后续独立动作，需确认仓库仍 private、原始字节与受限依赖边界均保留，不在
本文给出可误触发的 push 命令。不得上传凭据、受限 PDK/tool 安装或受限 upstream
checkout；已保存的失败、unknown 和 partial evidence 仍须随允许的交付范围保留。

ASAP7 LVT/TT 模型仍为 `qualified_revised`，独立数值 RC 标定未建立。综合
setup/electrical 合格不等于 postroute hold/DRC/antenna/fill/sign-off；R9.1 的
write_sdc 物理失败保留为历史失败，本地 mock 或新 adapter 源码不能宣称修复
已获 native 资格。用户授权修订项目不等于 instructor approval，本文不进行
课程提交、教师联系或外部发布。
