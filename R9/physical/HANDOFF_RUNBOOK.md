# 主流程关闭后的条件物理执行

本说明只给出关闭后的操作顺序。编写时主实验仍在 E 阶段；**现在不能启动物理 keeper、owner 时钟或原生任务**。以下命令没有在编写本说明时执行。已完成的软件测试不需为阅读或使用本说明重新运行，也不增加审计流程。

现有用户授权覆盖条件物理工作；这里的 handoff 是主执行器对真实关闭状态的交接记录，不是要求用户再次审批。必须等实际主流程关闭、原生操作全部终止，并收到执行器的明确交接。不能填写预期成功状态来代替这些事实。

## 1. 固定路径与终端

下面的 PowerShell 命令统一从 R9 根目录运行，显式固定 Ubuntu-24.04 发行版，与主实验及现有物理准备包一致，不依赖 Windows 默认发行版。每条 `wsl.exe -d Ubuntu-24.04 -e python3 ...` 使用独立解释器，避免混用主流程与物理流程的同名运行库。

```powershell
Set-Location -LiteralPath 'D:\Cadence_projects\6693_genus_optim\R9'
```

| 对象 | 实际路径 |
|---|---|
| Windows R9 根 | `D:\Cadence_projects\6693_genus_optim\R9` |
| WSL R9 根 | `/mnt/d/Cadence_projects/6693_genus_optim/R9` |
| 人可见远程入口 | 已建立的 MobaXterm SSH：`sh4801@cadpc12.ee.columbia.edu:22` |
| 主 epoch2 远程根 | `/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PROJECT_R9_1_EPOCH2_20261028` |
| 独立物理远程根 | `/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_1_20261028` |
| 共用原生资源锁 | `/user/stud/fall25/sh4801/codex-runs/GENUS_ASAP7_SHA256_RANDOM_V1_20261023_R1/.expensive_job.lock` |
| 独立物理 owner | Windows `D:\Cadence_projects\6693_genus_optim\R9\physical\control\owner`；WSL `/mnt/d/Cadence_projects/6693_genus_optim/R9/physical/control/owner` |
| 实际 baseline 输入 | `physical/prepared/baseline_20261028_v1/` |
| baseline 请求 / 计划 | `physical/prepared/baseline_20261028_v1/request.json`；`physical/prepared/baseline_20261028_v1/bundle/plan.json` |
| baseline 准备依据 | `physical/prepared/baseline_20261028_v1/preparation_receipt.json` |
| 保留的 LEF / 环境观察 | `physical/source_inputs/lef_geometry.json`；`physical/source_inputs/environment_v2.json` |

保持已授权的 MobaXterm 会话作为远程入口；WSL 是后续结构化控制面。本流程是 Innovus/Conformal batch，不启动 Virtuoso、CIW 或 OA 操作。若原会话丢失，按项目现行连接说明恢复已授权入口，不从课程手册推断或更换主机。

baseline 已重放五次 fresh baseline 和两个资格 fixture。MME 的 B02/B04/B05 面积均为1304.25390；实际输入按 `(area, run_id)` 的确定性平局规则选 B02，B05没有被略过。固定 core 为 `[8.64,8.64,272.592,273.24]`，die 为 `[0,0,281.232,281.88]`，共77个固定引脚，坐标属于原4x LEF空间。后续候选必须复用这些几何和引脚。版本预期是 `21.16-s078_1`，原生实际版本仍由 pilot 检查。

## 2. 从真实主结果决定分支

| 所需来源 | 路径及含义 |
|---|---|
| 原始 frozen 主合同 | `control/frozen/r9_1_epoch2/contract.json` |
| baseline 选择锁 | `control/epoch2/selections/baseline_lock.json`，当前真实选择为 MME |
| winner 锁 | `control/epoch2/selections/winner_lock.json`，**尚未知；不得手工填候选** |
| 最终科学判定 | `results/epoch2/completion.json`，必须读取实际 `status` / `winner_confirmed` |
| 科学 owner 投影 | `results/epoch2/completion_owner.json`，供 `--main-owner` 使用 |
| 原生 keeper 的关闭收据 | `control/owner_r9_1_epoch2/keeper_return.json`，供 handoff 的 `owner_return` 使用 |
| 主收据目录 | `results/epoch2/trials/` |
| 主试验生命周期 | `results/epoch2/lifecycle.jsonl`，供输入准备的 `--ledger` 使用 |
| 原生预算账本 | `control/owner_r9_1_epoch2/ledger.jsonl`，以及存在时的 `publication_ledger.jsonl`，供 handoff 使用 |
| 主试验控制记录 | `control/epoch2/trials/` |

`completion_owner.json` 和 `keeper_return.json` 不是同一种收据；`results/.../lifecycle.jsonl` 也不能替代包含 phase/admission/terminal 事件的 owner 预算账本。

只读显示真实结果，不创建缺失文件：

```powershell
@'
from pathlib import Path
import json
for name in ('results/epoch2/completion.json',
             'results/epoch2/completion_owner.json',
             'control/owner_r9_1_epoch2/keeper_return.json',
             'control/epoch2/selections/winner_lock.json'):
    p=Path(name)
    if not p.is_file():
        print(json.dumps({'path':name,'available':False}));continue
    v=json.loads(p.read_bytes())
    print(json.dumps({'path':name,'available':True,'status':v.get('status'),
                      'winner_confirmed':v.get('winner_confirmed'),
                      'ended_utc':v.get('ended_utc'),'value':v.get('value')}))
'@ | wsl.exe -d Ubuntu-24.04 -e python3 -
```

**完整比较分支**：只有实际 completion 的 `status` 以 `complete_` 开头且 `winner_confirmed` 为 true，才执行下一节 winner/repeat 准备。准备器会独立重放确认阶段，并从实际三次 winner confirmation 中选择映射输入；命令中不填候选名称。

**仅 baseline 资格分支**：主 owner 已真实关闭，但没有通过最终确认的 winner 时，可以按已授权的条件物理范围只冻结 baseline pilot。不得把主阶段的“最佳观察值”写成 confirmed winner。baseline-only 合同只有一次预声明试验，不能运行后修改合同补入候选；它不会形成物理比较结论。

如果主 owner 仍活动、存在未终止原生操作或没有明确交接，停在本地输入准备，不执行第6节及之后的启动命令。

## 3. 仅在已确认 winner 后准备另外两个输入

现有 baseline 保持原样。以下两个新目录采用独立名称，存在即停止，不覆盖旧包。使用的实际 winner 从主收据解析，不手填。

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 physical/prepare_inputs.py --main-contract control/frozen/r9_1_epoch2/contract.json --baseline-lock control/epoch2/selections/baseline_lock.json --receipts results/epoch2/trials --ledger results/epoch2/lifecycle.jsonl --trial-control control/epoch2/trials --main-owner results/epoch2/completion_owner.json --baseline-plan physical/prepared/baseline_20261028_v1/bundle/plan.json --environment physical/source_inputs/environment_v2.json --output physical/prepared/winner_20261028_v1 --role confirmed_winner --version 21.16-s078_1

wsl.exe -d Ubuntu-24.04 -e python3 physical/prepare_inputs.py --main-contract control/frozen/r9_1_epoch2/contract.json --baseline-lock control/epoch2/selections/baseline_lock.json --receipts results/epoch2/trials --ledger results/epoch2/lifecycle.jsonl --trial-control control/epoch2/trials --baseline-plan physical/prepared/baseline_20261028_v1/bundle/plan.json --environment physical/source_inputs/environment_v2.json --output physical/prepared/baseline_repeat_20261028_v1 --role baseline_repeat --version 21.16-s078_1
```

两个命令均为本地重放和准备，不启动 owner 或 EDA。它们保留实际主网表/SDC，使用相同原始五个LVT/TT库、原techLEF、匹配cellLEF/QRC、几何、引脚与原规则电源网。若版本或 adapter 来源与现有 baseline 不一致，保留错误；需要重新准备时使用新的版本目录，不改旧计划或放松工艺。

## 4. 冻结本次物理合同（二选一）

完整比较：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 physical/freeze.py --baseline physical/prepared/baseline_20261028_v1 --winner physical/prepared/winner_20261028_v1 --repeat physical/prepared/baseline_repeat_20261028_v1 --output physical/control/frozen_contract.json
```

只有 baseline 资格：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 physical/freeze.py --baseline physical/prepared/baseline_20261028_v1 --output physical/control/frozen_contract.json
```

只执行符合真实主结果的一个分支。冻结器会重放主证据，绑定完整 bundle 文件集合、producer、工具/启动文件观察、原始 golden 和库派生依据。此时仍没有启动物理时钟。合同存在时不能再次生成覆盖它。

## 5. 真实关闭后生成 handoff 与 managed roots

以下代码**必须在实际主 keeper 关闭且执行器明确交接后**运行。唯一待填项是 `handoff_reference`：填写执行器真实交接消息或记录的标识；不要使用下面的 `None`，也不要预填成功日期。它只是来源记录，不构成额外人工审批。

代码从实际关闭收据与预算账本推导 `main_quiescent`，有活动 phase、未终止 admission 或缺失关闭收据都会拒绝写 handoff。它不停止主流程，也不会为其制造关闭收据。

```powershell
@'
from pathlib import Path
import hashlib,json

root=Path.cwd()
handoff_reference=None  # 待填：实际执行器交接消息/记录标识
if not isinstance(handoff_reference,str) or not handoff_reference.strip():
    raise SystemExit('必须先有真实关闭后的明确交接来源；本说明不预填该字段')

def read(path):return json.loads((root/path).read_bytes())
def ref(path):
    p=(root/path).resolve();raw=p.read_bytes()
    return {'path':p.relative_to(root).as_posix(),'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)}
def write_new(path,value):
    with (root/path).open('xb') as f:
        f.write((json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode())

main_contract='control/frozen/r9_1_epoch2/contract.json'
owner_return='control/owner_r9_1_epoch2/keeper_return.json'
terminal=read(owner_return)
if terminal.get('status') not in ('closed','budget_exhausted') or not isinstance(terminal.get('ended_utc'),(int,float)):
    raise SystemExit('实际主 keeper 尚未返回终态')
if terminal['ended_utc']<terminal.get('started_utc',float('inf')) or any(p.get('status')=='active' for p in terminal.get('phases',{}).values()):
    raise SystemExit('主 owner 仍有活动或不一致的时钟区间')

sources=['control/owner_r9_1_epoch2/ledger.jsonl']
publication='control/owner_r9_1_epoch2/publication_ledger.jsonl'
if (root/publication).is_file():sources.append(publication)
events=[]
for name in sources:
    events += [json.loads(line) for line in (root/name).read_text().splitlines() if line.strip()]
admitted={e['operation_id'] for e in events if e.get('event') in ('native_admitted','mutation_admitted')}
settled={e['operation_id'] for e in events if e.get('event') in ('native_terminal','mutation_terminal') and e.get('terminal') is True}
opened={e['phase_id'] for e in events if e.get('event')=='phase_started'}
closed={e['phase_id'] for e in events if e.get('event')=='phase_finished'}
if admitted-settled or not opened or opened!=closed:
    raise SystemExit('主预算账本仍有未终止 operation 或未关闭 phase')

control=root/'physical/control';control.mkdir(parents=True,exist_ok=True)
snapshot='physical/control/main_budget_ledger_snapshot.jsonl'
with (root/snapshot).open('xb') as f:
    for e in events:f.write((json.dumps(e,sort_keys=True,separators=(',',':'))+'\n').encode())
write_new('physical/control/handoff_v1.json',{
    'schema':'r9_physical_quiescent_handoff_v1',
    'main_quiescent':not(admitted-settled) and opened==closed,
    'handoff_token':handoff_reference,
    'main_contract':ref(main_contract),'owner_return':ref(owner_return),
    'ledger':ref(snapshot),'main_budget_sources':[ref(p) for p in sources]})

roots=read('control/development/managed_roots_epoch2.json')
physical_root='/workdir/sh4801_codex_EECS6693_DA1_20261016_R2/SHA256_ASAP7_PHYSICAL_R9_1_20261028'
if physical_root not in roots:roots.append(physical_root)
write_new('physical/control/managed_roots.json',roots)
print('实际关闭 handoff 和完整继承的 managed roots 已保存；尚未启动物理 owner')
'@ | wsl.exe -d Ubuntu-24.04 -e python3 -
```

保留主流程已有 managed roots，再加入物理根，不删除旧根以减小资源统计。该步骤仅写本地交接数据。若任何输出已经存在，保留原文件并停止；不通过重跑生成新的假交接或覆盖部分失败记录。

## 6. 只读资源观察、owner prepare、部署清单

在仍有效的 MobaXterm 入口后，用结构化 SSH 只读观察确切新根和资源身份：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 -m physical.control_runtime.context --observe --managed-roots physical/control/managed_roots.json --output physical/control/prestart_facts.json
```

此命令不创建远程目录、不运行 Cadence。随后准备独立 owner 和一次性部署清单：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 -m physical.control_runtime.owner prepare --contract physical/control/frozen_contract.json --handoff physical/control/handoff_v1.json --managed-roots physical/control/managed_roots.json --prestart-facts physical/control/prestart_facts.json

wsl.exe -d Ubuntu-24.04 -e python3 -m physical.control_runtime.stage_package --facts physical/control/prestart_facts.json
```

这两条仍不启动时钟或 EDA。新远程 leaf 必须真实不存在；不预先手工 `mkdir` 它，也不重建现有锁。`stage_package` 保存 bootstrap/deployment/allocation 清单。后面的 setup 在实际运行时会重新观察资源，预备观察不会代替 fresh admission。

## 7. 启动唯一 keeper，然后串行 campaign

**这里开始独立六小时时钟。只有主流程已实际关闭并完成上述交接后才能执行。** 预算包含 setup、等待、传输、失败、工具和 proof：总21600秒，最多3次，每次最多7200秒，每次含60秒cleanup，总 owner 保留600秒。三个完整7200秒上限无法同时耗尽。

可在一个持续存在的终端运行准确 keeper CLI：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 -u -m physical.control_runtime.owner keeper
```

自动执行器需要后台 keeper 时，使用下面的等价启动方式，**与上一条二选一，不启动第二个 keeper**：

```powershell
$physicalWork = 'D:\Cadence_projects\6693_genus_optim\R9'
$physicalKeeperOut = Join-Path $physicalWork 'physical\control\keeper_stdout.log'
$physicalKeeperErr = Join-Path $physicalWork 'physical\control\keeper_stderr.log'
foreach ($physicalExisting in @($physicalKeeperOut,$physicalKeeperErr,(Join-Path $physicalWork 'physical\control\owner\keeper_identity.json'))) {
    if (Test-Path -LiteralPath $physicalExisting) { throw '已有 keeper 身份或日志；保留并接回原状态，不重启时钟' }
}
$physicalKeeperProcess = Start-Process -FilePath 'wsl.exe' -ArgumentList @('-d','Ubuntu-24.04','-e','python3','-u','-m','physical.control_runtime.owner','keeper') -WorkingDirectory $physicalWork -WindowStyle Hidden -RedirectStandardOutput $physicalKeeperOut -RedirectStandardError $physicalKeeperErr -PassThru
$physicalKeeperProcess.Id
```

Windows PID 只表示 launcher 已启动，不能代表 owner 准入成功。等到实际 `physical/control/owner/keeper_identity.json` 出现，再在另一个控制调用中运行：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 -m physical.control_runtime.owner status
wsl.exe -d Ubuntu-24.04 -e python3 physical/campaign.py --contract physical/control/frozen_contract.json
```

`status` 验证现存 keeper 的 PID/birth/boot 和原始时钟。campaign 自动完成一次 bootstrap/deploy、关闭 setup、打开 P，然后严格串行 baseline pilot → confirmed winner → baseline repeat。baseline-only 合同只执行 pilot。**不要另外调用 owner `start P` 或手工再执行 setup。** baseline 的原规则导入、电源网、提取/报告或最终LEC未通过时，保留失败并停止比较，不修改工艺、忽略违规或自动重试。

## 8. 未终止操作与终态

如果 campaign 返回 `reconcile`，先处理原操作，不能启动下一次。对于真实 trial 的 `physical/control/pending_operation.json`，按它保存的原 run_id 接回：

```powershell
@'
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path('physical').resolve()))
from execute import reconcile
pending=json.loads(Path('physical/control/pending_operation.json').read_bytes())
print(json.dumps(reconcile(pending['run_id'])))
'@ | wsl.exe -d Ubuntu-24.04 -e python3 -
```

此命令使用已保存的 request/context/spec 和原 deadline，不申请新 slot，不重新 launch。若 pending 属于 setup mutation，或 trial 的 pending 文件缺失而预算账本仍有未终止 admission，应从实际保存的 owner resource receipt / `physical/control/trials/<run_id>/` 恢复相同 operation；本说明不猜测 handle，也不以重跑 setup 代替恢复。跨 boot、丢失真实身份等情况保留为未解决状态。

trial 被实际确认 terminal 后，可以再次附着同一 campaign：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 physical/campaign.py --contract physical/control/frozen_contract.json
```

它读取已有收据/账本继续或结束；不会重开已关闭的 P。若 keeper 已耗尽原预算，仍只允许观察和结清旧 handle，不能续期或新建替代 owner。

campaign 正常结束会写 `physical/control/closure_pending.json` 和 `physical/control/owner/close_keeper.json`。这些请求文件不是关闭证明；等待实际 `physical/control/owner/keeper_return.json`。确认真实 return 存在且没有 pending operation 后，执行一次：

```powershell
wsl.exe -d Ubuntu-24.04 -e python3 physical/campaign.py --finalize
```

如果 keeper 已先到期而尚无 `closure_pending.json`，先恢复未终止 handle，再附着一次同一 campaign，让它根据真实终态生成 disposition；不手填 closure_pending。`final_disposition.json` 已存在时读取现有结果，不重复 finalize 覆盖它。

最终输出：

| 输出 | 内容 |
|---|---|
| `physical/results/trials/*.json` | 每次实际物理尝试、失败、成本、原始报告重放和最终LEC |
| `physical/control/owner/keeper_return.json` | 独立 owner 的真实关闭时钟与phase终态 |
| `physical/final_disposition.json` | 真实 terminal 状态、未解决操作集合、来源引用和限定比较结论 |
| `results/epoch2/physical/cost.json` | 独立物理费用；只有最终结清后 `cost_final:true` |
| `results/epoch2/physical/postroute.json` | 实际postroute面积/几何/时序/电气/DRC/连通性/proof，逐次绑定实际主输入收据 |

只有真实 raw replay 合格的数据进入物理结论。保留 predictive ASAP7 TT、原`qualified_revised`/未独立校准RC的范围；固定die/core不能声称die缩小，单次winner观察也不是跨seed统计优势。没有原生物理结果时，报告仍只保留综合阶段结论。
