# R8 最终发布步骤

本文件是操作参考；实际执行状态以 `control/owner_r8/`、`reports/publication_commit.json` 和最终交付文件为准，不应把示例命令当作已执行记录。

本步骤仅用于当前 campaign 已返回之后的本地交付。不要改动已冻结 runtime/config、历史 R7 或重开任何阶段。`tools/r8_owner.py finish` 没有 `publication_commit` 参数，不能用普通 finish 替代下文的预留尾段提交。

## 1. 前提及发布阶段

确认当前 campaign 进程已返回，并读取真实 `results/r8_campaign/summary.json`；八个前置阶段均已结束，最后 native 的 terminal 已确认。如果 campaign 部分完成，报告保持 partial；未启动阶段不能假装完成，应由 root 按已有 owner 的 skip 接口和真实 gate 原因关闭。此文件不执行任何自动 skip。

以下在 PowerShell 中执行；不要重用已存在的目标 PDF/PPTX/ZIP 文件名。最终 PPTX 可在 active 发布阶段完成：它只包含已结束 campaign 的试验/确认结果与相应试验成本，不包含尚未结算的 owner 总成本，因此无需在尾段重新导出。

```powershell
$r8Root = 'D:\Cadence_projects\SHA256_ASAP7_PROJECT_R8_20261026'
$r8Python = 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$r8Node = 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe'
Set-Location -LiteralPath $r8Root
wsl.exe --exec python3 -B /mnt/d/Cadence_projects/SHA256_ASAP7_PROJECT_R8_20261026/tools/r8_owner.py status
wsl.exe --exec python3 -B /mnt/d/Cadence_projects/SHA256_ASAP7_PROJECT_R8_20261026/tools/r8_owner.py start --phase R8_publish
```

尽快开启发布阶段，因为上一阶段结束后的空档会计入发布阶段 prestart；实际 deadline 不能简单取“现在 +2400”。若该阶段已 active，继续原实例，不再 start。

## 2. 在 active 阶段完成预览 PDF、最终结果型 PPTX 及视觉检查

```powershell
& $r8Python -B tools/r8_finalize.py
& $r8Python -B tools/r8_build_report.py --phase-costs reports/costs_summary.json --allow-partial --build-dir reports/build/preseal --output reports/build/preseal/PROJECT_REPORT_EN_PRESEAL.pdf
New-Item -ItemType Directory -Path reports/source -Force | Out-Null
Copy-Item -LiteralPath reports/build/preseal/report_data.json -Destination reports/source/slides_report_data.json
& $r8Node tools/r8_build_slides.mjs reports/build/preseal/report_data.json reports/output/PROJECT_PRESENTATION_EN.pptx reports/build/slides
```

预览 `reports/build/preseal/report_page-*.png` 和 `reports/build/slides/slide_*.png`，修正仅限报告代码的排版问题。最终 PPTX 在此阶段视觉复核完毕，后续保持原文件；留出默认最终 PDF 文件名。两个生成器都拒绝覆盖目标文件；PDF 若需再次预览，使用新私有 build 目录和新输出名。预览 PDF 中的 owner 成本仍为未结算快照，不能把它当最终 PDF。将已供最终幻灯片使用的 `report_data.json` 保存为 `reports/source/slides_report_data.json`，便于检查其原始数值。

原发布上限 2400 s，其中保留 300 s。提交前 `ClosureBudget.remaining('R8_publish')` 必须至少为 300 s，最好另外留出正常调用余量；已使用 prestart+active 时间不能超过 2100 s。先测得 PDF 生成时间，确认最终成本/PDF 刷新、视觉快速复核和压缩可在 300 s 内完成再提交。PPTX 的串行验证和逐页渲染可能超过 300 s，因此在此 active 阶段一次完成，不放进尾段。

## 3. 一次性提交阶段并计入原 300 秒尾段

下列 PowerShell here-string 仅把 ASCII Python 源码传给原 WSL 时钟域，不包含密码、SSH 或 EDA。它调用既有 API，不修改 frozen owner CLI。只执行一次。

```powershell
@'
import json, sys
from pathlib import Path
root=Path('/mnt/d/Cadence_projects/SHA256_ASAP7_PROJECT_R8_20261026')
sys.path.insert(0,str(root/'src'))
from genus_random.closure_budget import ClosureBudget
from genus_random.ledger import atomic_json
out=root/'reports/publication_commit.json'
if out.exists(): raise ValueError('Existing publication commit; never repeat')
budget=ClosureBudget(root/'control/owner_r8')
campaign=json.loads((root/'results/r8_campaign/summary.json').read_bytes())
status='complete' if campaign.get('status')=='complete' else 'incomplete'
row=budget.finish('R8_publish',status,{
    'publication_type':'local_R8_three_method_pilot_delivery',
    'campaign_status':campaign.get('status'),
    'canonical_publication':False,'original_conditional_C_complete':False,
    'tail_purpose':'refresh final phase costs and PDF, retain reviewed result-only PPTX, package and keeper return'
},publication_commit=True)
record={'schema':'r8_publication_commit_v1','phase_finish':row,
    'tail_deadline_utc':min(row['original_deadline_utc'],row['ended_utc']+row['conservative_tail_charge_s']),
    'tail_deadline_monotonic':row['ended_monotonic']+row['conservative_tail_charge_s'],
    'clock_domain':row['clock_domain']}
atomic_json(out,record)
print(json.dumps(record))
'@ | wsl.exe --exec python3 -B -
```

提交失败时不要普通 finish、重开阶段或重新分配 300 s。只有实际成功写入 publication ledger 的 phase_finished 才使阶段最终成本成立。阶段关闭后 keeper 不再对尾段进行自动超时监督，因此必须使用此次记录的 deadline；不能拿原 phase deadline 的更多剩余时间当额外尾段。

## 4. 在此次尾段内刷新最终交付

```powershell
$r8Commit = Get-Content reports/publication_commit.json -Raw | ConvertFrom-Json
& $r8Python -B tools/r8_finalize.py --deadline-utc $r8Commit.tail_deadline_utc
& $r8Python -B tools/r8_build_report.py --phase-costs reports/costs_summary.json --allow-partial --build-dir reports/build/final --output reports/output/PROJECT_REPORT_EN.pdf
Copy-Item -LiteralPath reports/build/final/report_data.json -Destination reports/source/final_report_data.json
```

此时 `costs_summary.json` 应有全部九个阶段的已记录 charge，publication 的 300 s 已经包含其中。核对最终 PDF 的状态、实际成本页、面积和时间轴；PPTX 保留先前视觉复核过的相同终态 campaign 数值。将最终 PDF 数据保存为 `reports/source/final_report_data.json`。PDF 工具本身没有尾段截止参数，root 调用它时必须使用当前剩余时间作为进程等待上限并持续留意 deadline。若生成失败或超时，保留已有文件并明确报告局限，不伪造完整交付。

随后关闭 keeper（owner 阶段已在步骤 3 结束），短暂等候并实际读取 `control/owner_r8/keeper_return.json` 的 `status=closed`。最多等 5 秒，且仍须在尾段内。这样归档可以包含真正的 keeper 返回记录。

```powershell
wsl.exe --exec python3 -B /mnt/d/Cadence_projects/SHA256_ASAP7_PROJECT_R8_20261026/tools/r8_owner.py close
Get-Content control/owner_r8/keeper_return.json -Raw
& $r8Python -B tools/r8_finalize.py --package-only --deadline-utc $r8Commit.tail_deadline_utc --package D:/Cadence_projects/6693_PROJECT/SHA256_ASAP7_PROJECT_R8_20261026.zip
```

`Get-Content` 前应等实际返回出现，不能把 close 请求文件当实际返回。`--package-only` 不重写已供英文报告使用的中文/成本快照；归档按文件检查 UTC deadline，完成后再次检查。若抛出 TimeoutError，已有 ZIP 可能不完整或已超时，不能声称它在原尾段内完成。不要覆盖该 ZIP，保留失败事实。若 keeper 已退出使 WSL 时钟域关闭，后续不能以新 WSL monotonic 值代替原时钟；仍可使用原 UTC 截止时间和记录的返回时间判断剩余尾段。

## 5. 包含范围与真实外部依赖

R8 原始 code/config/RTL/flow/verification/control/results/runs/research/reports 按交付筛选进入 `R8/`；`reports/source/` 和 `reports/output/` 保留，`reports/build/` 私有预览、PNG 和候选文件不进归档。未复制 PDK `.lib/.lib.gz/.lef/.qrc/.tch/.db`、工具安装、运行锁或缓存。它不是额外审计/校验清单。

`dependencies/SHA256_ASAP7_MODEL_R7_CHECKPOINT_20261026.zip` 原样进入包。已核对其成员包含当前 preparation 直接引用的 model receipt、selected manifest、baseline、prior preparation、model validator 和 tool snapshot，以及历史原始结果。R7 本身保持原字节，不重开 owner。

`dependencies/functional_parent/` 包含原 experiment.lock.json、functional_001 正负 receipt/输入/日志/已编译测试二进制、原测试平台与功能解析器、四个 RTL、已绑定 NIST ZIP 与 secworks 九块测试来源。NIST ZIP 是明确的公开功能向量来源，作为唯一额外输入归档例外保留。原功能 parser 还验证外部 Verilator 5.050 的二进制/include 文件，路径在 `6693_PROJECT_R2_20261022/runs/dependencies/verilator-5.050`；这些工具安装字节没有打包。收据的绝对路径、Cadence/许可证、课程环境、授权 PDK 都是跨机器复现的真实依赖，因此不宣称包可完全独立重跑。
