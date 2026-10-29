# R9.2 主阶段终止后的物理交接命令

**主阶段仍活动时，只能读取原 69077/18263 工具句柄等待；不得执行下文物理观察、输入准备、freeze、owner、setup 或 native 命令。** 本文只是操作模板，未执行。先等主 keeper **69077**、controller **18263** 都由原工具句柄返回真实 `exit_code`，完成主阶段最终收据/费用/账本结算，确认无 pending operation。`close_keeper.json`、`keeper_return.json` 单独存在都不能代替实际工具退出。

命令依据当前实际 CLI；`execute.py`、`environment()`、`reporting_projection()` 没有独立 CLI，下面对它们使用实际 Python API，不虚构 `--reconcile`/`--export` 选项。课程 MobaXterm/cadpc12 入口及当前 WSL boot 必须延续；不在这里另开 SSH 客户端、重置 WSL、运行 Innovus help/version 探针或重开主 owner。

各 Bash 代码块都自带 cwd/profile/PYTHONPATH，可作为独立 WSL Bash 调用执行；同一块内的数组与分支一起复制。keeper/controller 使用 `exec`，使该调用真正返回 Python 进程的退出状态，不额外包住一个长期交互 shell。

## 1. root 取得两个真实工具返回

root 使用原工具句柄分别读取，未返回时保留原句柄继续等待，不创建“已退出”记录：

```javascript
text(await tools.write_stdin({session_id:69077,chars:"",yield_time_ms:1000,max_output_tokens:4000}));
text(await tools.write_stdin({session_id:18263,chars:"",yield_time_ms:1000,max_output_tokens:4000}));
```

仅在两个回包都含真实整数 `exit_code` 后，由 root 将这两个**实际最终回包原样**保存为下面的 JSON 文件。这里不提供虚构回包，不把退出码预填为 0：

- `control/r9_2_development/keeper69077_tool_return.json`
- `control/r9_2_development/controller18263_tool_return.json`

若 root 已经保存了真实 `control/r9_2_development/main_exec_returns.json`，保持其字节，跳过下面的创建命令。否则，两个真实回包保存后，在 WSL 执行：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 - <<'PY'
from pathlib import Path
import json
from control_runtime.owner import reference
root=Path.cwd();control=root/'control/r9_2_development'
handles=json.loads((root/'physical_r9_2/config/main_exec_handles.json').read_bytes())
value={k:handles[k] for k in ('owner_id','epoch_id','protocol_id')}
value['schema']='r9_2_main_exec_returns_v1'
sources={}
for role,prefix in (('keeper','keeper'),('controller','controller')):
    session=handles[role]['exec_session_id']
    path=control/(prefix+str(session)+'_tool_return.json')
    returned=json.loads(path.read_bytes())
    if type(returned.get('exit_code')) is not int:
        raise ValueError(str(path)+' is not an actual final tool return; keep waiting')
    value[role]={'exec_session_id':session,'terminal':True,'exit_code':returned['exit_code']}
    sources[role]=reference(path)
value['source_refs']=sources
with (control/'main_exec_returns.json').open('xb') as f:
    f.write((json.dumps(value,sort_keys=True,indent=2)+'\n').encode())
print(json.dumps(value,indent=2))
PY
```

非零返回保留原值。合格 winner 比较要求两者都为 0；baseline-only partial 只有在实际 keeper/owner/费用/所有操作均已终止时才可能成立。归一化主 owner 缺失、仍未结算或有 pending 时，停在这里，由主流程处理原有身份，不能手工制造 completion。

## 2. 精确账本拼接、交接引用和主证据选择

下面的 `ledger` 是**主 owner 预算账本**：`ledger.jsonl` 后直接拼接存在时的 `publication_ledger.jsonl`，不添加换行或改写记录。它与用于 baseline/winner 重放的 **`results/r9_2_epoch1/lifecycle.jsonl` 不同**。

此命令只在第 1 步的两个真实终态已经保存后执行。所有输出独占创建；存在时不覆盖。它先写候选 handoff，真实 guard 和 selected-baseline 重放都通过后才发布最终 handoff：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 - <<'PY'
from pathlib import Path
import json,uuid
from control_runtime import owner
from main_binding import selected_baseline
root=Path.cwd();physical=root/'physical_r9_2';control=physical/'control'
control.mkdir(parents=True,exist_ok=True)
main_owner=root/'control/owner_r9_2_epoch1'
results=root/'results/r9_2_epoch1'
contract=root/'control/frozen/r9_2_epoch1/contract.json'
returns=root/'control/r9_2_development/main_exec_returns.json'
actual=json.loads(returns.read_bytes())
for role in ('keeper','controller'):
    if actual.get(role,{}).get('terminal') is not True or type(actual[role].get('exit_code')) is not int:
        raise ValueError('Actual tool return remains unknown: '+role)
raw=(main_owner/'ledger.jsonl').read_bytes()
publication=main_owner/'publication_ledger.jsonl'
if publication.exists():raw+=publication.read_bytes()
combined=control/'main_owner_budget_ledger.jsonl'
with combined.open('xb') as f:f.write(raw)
normalized=results/'completion_owner.json'
if not normalized.is_file():normalized=results/'partial_owner.json'
completion_path=results/'completion.json'
published=json.loads(completion_path.read_bytes()) if completion_path.is_file() else {}
comparison=(published.get('winner_confirmed') is True
    and published.get('status') in ('complete_target_met','complete_below_target')
    and all(actual[role]['exit_code']==0 for role in ('keeper','controller')))
roles=['baseline_pilot','confirmed_winner','baseline_repeat'] if comparison else ['baseline_pilot']
handoff={'schema':'r9_physical_quiescent_handoff_v1','main_quiescent':True,
    'handoff_token':'R9_2_PHYSICAL_'+uuid.uuid4().hex,
    'main_contract':owner.reference(contract),
    'owner_return':owner.reference(main_owner/'keeper_return.json'),
    'ledger':owner.reference(combined),'main_owner':owner.reference(normalized),
    'exec_returns':owner.reference(returns),'planned_physical_roles':roles}
if completion_path.is_file():handoff['completion']=owner.reference(completion_path)
draft=control/'main_handoff_candidate.json'
with draft.open('xb') as f:f.write((json.dumps(handoff,sort_keys=True,indent=2)+'\n').encode())
owner.verify_handoff(draft,{'main_contract':handoff['main_contract'],
    'attempts':[{'role':role} for role in roles]})
baseline=selected_baseline(contract,root/'control/r9_2_epoch1/selections/baseline_lock.json',
    results/'trials',results/'lifecycle.jsonl',root/'control/r9_2_epoch1/trials')
final=control/'main_quiescent_handoff.json'
with final.open('xb') as f:f.write(draft.read_bytes())
print(json.dumps({'handoff':owner.reference(final),'roles':roles,
    'selected_baseline_run':baseline['receipt']['run_id'],
    'selected_baseline_candidate':baseline['receipt']['candidate']},indent=2))
PY
```

此 guard 会重新核对当前 R9.2 的合同、实际 keeper return、全部已关闭 phase、操作终态、真实收据、最终费用、两个指定工具返回与 pending 状态。比较分支还会重放 published winner / winner lock / accepted confirmation。没有通过时不继续。部分主研究即使有 screening minimum，也不能据此进入 winner 分支。

## 3. 继承完整 managed roots，取得新的只读来源观察

先从**实际主 owner** 的名单继承全部历史根，仅增加新物理根与已有共享锁根；不修改主 owner 的原名单：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 - <<'PY'
from pathlib import Path,PurePosixPath
import json
from control_runtime import config as cfg
from control_runtime.owner import verify_managed_roots
root=Path.cwd()
roots=json.loads((root/'control/owner_r9_2_epoch1/managed_roots.json').read_bytes())
for path in (cfg.NATIVE_ROOT,str(PurePosixPath(cfg.SHARED_LOCK).parent)):
    if path not in roots:roots.append(path)
target=root/'physical_r9_2/control/managed_roots.json'
with target.open('xb') as f:f.write((json.dumps(roots,indent=2)+'\n').encode())
verify_managed_roots(target)
print(json.dumps(roots,indent=2))
PY

python3 -m control_runtime.context --observe \
  --managed-roots physical_r9_2/control/managed_roots.json \
  --output physical_r9_2/control/prestart_facts.json

python3 - <<'PY'
from pathlib import Path
import json
facts=json.loads(Path('physical_r9_2/control/prestart_facts.json').read_bytes())
if facts.get('workspace_exists') is not False or facts.get('workspace_identity') is not None:
    raise SystemExit('The exact new leaf is not absent; stop before preparing an owner')
PY

python3 physical_r9_2/derive_geometry.py --observe-lef \
  --output physical_r9_2/control/lef_geometry_postmain.json

python3 - <<'PY'
from pathlib import Path
import json
from prepare_inputs import environment
target=Path('physical_r9_2/control/environment_postmain.json')
value=environment()
with target.open('xb') as f:f.write((json.dumps(value,sort_keys=True,indent=2)+'\n').encode())
print(str(target))
PY
```

这里是实际 SSH 读取文件/来源，不启动 Innovus/Conformal。新根必须仍不存在；若发现已有根或旧尝试，先按其真实身份处理，不换名字避开。`21.16-s078_1` 是保持不变的原 flow 期望版本，不把它写成已新测版本；真实基线将核对实际工具头。不得在预算外跑 Innovus `--version`、help 或试探 SDC。

## 4. 三种角色的真实 prepare_inputs 参数

所有角色共用当前主合同、五次新 baseline 所在 receipt 目录与 **lifecycle**。baseline 的 LEF 面积按原 nominal0.30/site-grid 算法只派生一次；后续从它的 plan 继承几何/pins。

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

physical_prepare_args=(
  --main-contract control/frozen/r9_2_epoch1/contract.json
  --baseline-lock control/r9_2_epoch1/selections/baseline_lock.json
  --receipts results/r9_2_epoch1/trials
  --ledger results/r9_2_epoch1/lifecycle.jsonl
  --trial-control control/r9_2_epoch1/trials
  --handoff physical_r9_2/control/main_quiescent_handoff.json
  --environment physical_r9_2/control/environment_postmain.json
  --version 21.16-s078_1
)

python3 physical_r9_2/prepare_inputs.py "${physical_prepare_args[@]}" \
  --role baseline_pilot \
  --lef-facts physical_r9_2/control/lef_geometry_postmain.json \
  --output physical_r9_2/prepared/baseline_r9_2_epoch1

physical_comparison=$(python3 - <<'PY'
import json
from pathlib import Path
roles=json.loads(Path('physical_r9_2/control/main_quiescent_handoff.json').read_bytes())['planned_physical_roles']
if roles not in (['baseline_pilot'],['baseline_pilot','confirmed_winner','baseline_repeat']):
    raise ValueError('Unexpected physical role set')
print('yes' if len(roles)==3 else 'no')
PY
)

if [ "$physical_comparison" = yes ]; then
  python3 physical_r9_2/prepare_inputs.py "${physical_prepare_args[@]}" \
    --role confirmed_winner \
    --main-owner results/r9_2_epoch1/completion_owner.json \
    --baseline-plan physical_r9_2/prepared/baseline_r9_2_epoch1/bundle/plan.json \
    --output physical_r9_2/prepared/winner_r9_2_epoch1

  python3 physical_r9_2/prepare_inputs.py "${physical_prepare_args[@]}" \
    --role baseline_repeat \
    --baseline-plan physical_r9_2/prepared/baseline_r9_2_epoch1/bundle/plan.json \
    --output physical_r9_2/prepared/baseline_repeat_r9_2_epoch1
fi
```

分支读取 handoff 的真实 `planned_physical_roles`；baseline-only 跳过 winner/repeat，也不能随后扩展已冻结单角色合同。两个额外 bundle 是预先准备，**不是先执行 winner**。实际 native 顺序由控制器强制 baseline → 合格才 winner → baseline repeat。

## 5. canonical freeze、owner prepare、部署清单

在同一 shell 中，依实际已绑定的角色生成唯一 canonical 合同；这一步不创建 owner 或远端目录：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

physical_freeze_args=(
  --baseline physical_r9_2/prepared/baseline_r9_2_epoch1
  --output physical_r9_2/control/frozen_contract.json
)
physical_role_count=$(python3 - <<'PY'
import json
from pathlib import Path
roles=json.loads(Path('physical_r9_2/control/main_quiescent_handoff.json').read_bytes())['planned_physical_roles']
if roles not in (['baseline_pilot'],['baseline_pilot','confirmed_winner','baseline_repeat']):
    raise ValueError('Unexpected physical role set')
print(len(roles))
PY
)
if [ "$physical_role_count" = 3 ]; then
  physical_freeze_args+=(
    --winner physical_r9_2/prepared/winner_r9_2_epoch1
    --repeat physical_r9_2/prepared/baseline_repeat_r9_2_epoch1
  )
elif [ "$physical_role_count" != 1 ]; then
  printf '%s\n' 'Unexpected physical role set; stop' >&2
  exit 1
fi
python3 physical_r9_2/freeze.py "${physical_freeze_args[@]}"

python3 -m control_runtime.owner prepare \
  --contract physical_r9_2/control/frozen_contract.json \
  --handoff physical_r9_2/control/main_quiescent_handoff.json \
  --managed-roots physical_r9_2/control/managed_roots.json \
  --prestart-facts physical_r9_2/control/prestart_facts.json

python3 -m control_runtime.stage_package \
  --facts physical_r9_2/control/prestart_facts.json
```

如果该 owner/合同/输出已存在，不覆盖、不重建；先核对原身份。物理预算仍为 21600 秒、最多 3 次、单次最多 7200 秒，最终 reserve600 秒，无自动 retry；这不是新的主实验额度。

## 6. 单 keeper、一次 setup、串行 baseline-first

在独立持久在线 WSL 终端/工具 exec session 中，只启动一次 keeper。该终端同样先设置 cwd/profile/PYTHONPATH：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"
exec python3 -m control_runtime.owner keeper
```

保留它返回的新工具句柄与真实 PID/birth/boot。keeper 在此开始物理时钟并开启 setup；不要因无即时终态输出再启动第二个 keeper。

在控制终端立即执行一次 setup，然后启动一个 campaign controller：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

(
  set -o noclobber
  python3 -m control_runtime.mutation > physical_r9_2/control/setup_result.json
)
python3 - <<'PY'
from pathlib import Path
import json
value=json.loads(Path('physical_r9_2/control/setup_result.json').read_bytes())
print(json.dumps(value,indent=2))
if value.get('status')!='complete':raise SystemExit('Setup did not complete; stop before native')
PY

exec python3 physical_r9_2/campaign.py \
  --contract physical_r9_2/control/frozen_contract.json
```

setup 只有真实 `status=complete`、两个 mutation 均 terminal 时才继续；此时 setup phase 已自动关闭，campaign 自动开启 P。也可由 campaign 在 setup 活动时执行它，但**不可两种路径重复 setup**。这里使用显式 setup 路径，便于 root 观察其结果。

控制器使用固定 run ID：

1. `physical_r9_2_01_baseline_pilot`，首个真实 native 尝试，SDC 接口也在这次预算内验证。
2. 只有第 1 次 qualified 且成本终结，比较分支才运行 `physical_r9_2_02_confirmed_winner`。
3. 前述均 qualified 才运行 `physical_r9_2_03_baseline_repeat`。

任一不合格/失败会保留证据并停止比较；baseline-only 最多执行第 1 项。controller 的进程 exit0 只表示脚本返回，科学结果以真实 qualified 字段与 final disposition 为准，不从退出码推断成功。

## 7. 仅协调原 native handle，不重试

出现 `action=reconcile` 或 `physical_r9_2/control/pending_operation.json` 时，先让当前 controller 返回并保留其工具句柄。对已保存的同一个 native attempt 使用真实 API：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 - <<'PY'
from pathlib import Path
import json
import execute
pending=json.loads(Path('physical_r9_2/control/pending_operation.json').read_bytes())
run_id=pending['run_id']
if pending['operation_id']!=run_id+'_physical':raise ValueError('Pending identity mismatch')
print(json.dumps(execute.reconcile(run_id),indent=2))
PY
```

这只附着 `resume_spec.json` 保存的原 operation/deadline，不分配新尝试。若仍未知，保留 pending 并继续观察同一身份；不删除 marker、不改 run ID、不重启 owner。若报“already terminal”，停下来核对真实 receipt/账本和 marker 的断点，不把该错误当成重跑许可。

setup 未知属于 mutation，不适用 `execute.reconcile`，也不能重新执行默认 setup。新版的专用入口按原 manifest/admission 选择固定 operation，远端只读，使用保存的原 SDK request 和绝对 deadline；本地会追加观察与实际终态账本。bootstrap 未知时：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 -m control_runtime.mutation --reconcile bootstrap
```

若未知的是已经 admitted 的 deploy，使用同样前缀下的 `python3 -m control_runtime.mutation --reconcile deploy`。不调用第二次 apply，不创建新 ID/admission，不刷新原 request/deadline。缺 SDK intent、缺完成 receipt、部分写入、身份或 payload 不匹配时，继续 pending；不得把缺失证据推断为“尚未执行”。原 deadline 已过或 phase 已关闭仍允许只读观察，真实终态通过原有 late-reconciliation 规则结清；不重开 phase、不修改原失败/未知成本。

原 bootstrap 真实结清后，只有原 setup/owner/deadline 仍有效时，才能恢复剩余设置。`--resume-setup` 会跳过已终结成功的原操作；对早已预声明、从未 admitted 的 deploy，只有完全没有 SDK intent/receipt、owner receipt 或冲突 active 记录时，才做唯一首次正常 admission/apply。已 admitted 但 intent 缺失仍保持 pending，绝不按未启动重做。此行为与只读 `--reconcile` 明确分开：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

(
  set -o noclobber
  python3 -m control_runtime.mutation --resume-setup > physical_r9_2/control/resume_setup_result.json
)
python3 - <<'PY'
from pathlib import Path
import json
value=json.loads(Path('physical_r9_2/control/resume_setup_result.json').read_bytes())
print(json.dumps(value,indent=2))
if value.get('status')!='complete':raise SystemExit('Original setup is not complete; no native campaign may start')
PY
exec python3 physical_r9_2/campaign.py --contract physical_r9_2/control/frozen_contract.json
```

若 deploy 也曾未知，先只读 reconcile deploy，再 resume 使 setup 在原有效阶段内正式闭合；`--reconcile` 单个 mutation 的 complete 不等于整个 setup complete。过期/已关闭的 setup 不允许 resume 或开启 P。原 admission 前已留下不完整 facts/context 的断点也保持拒绝，不能覆盖它们或借此重置预算。

native pending 真实结算后，keeper 仍活动且预算可用时，可再次运行同一个 campaign 命令；它读取已终结收据，仅推进下一预声明角色：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 physical_r9_2/campaign.py \
  --contract physical_r9_2/control/frozen_contract.json
```

## 8. close、实际返回、disposition 与 projection

正常 controller 会完成/partial-close P，写 `closure_pending.json` 和 `close_keeper.json` 后返回。root 再等待**实际物理 keeper 和 controller 工具句柄**返回；不要只看到 close marker 就宣布结束。只有无活动 phase 且原操作均终结时，手工补充 close 请求的实际 CLI 才是：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 -m control_runtime.owner close
```

此命令不会关闭活动 phase，也不能结算未知操作。若 controller 中断而 P 仍活动，应先协调既有 attempt，再用同一 campaign 命令恢复其实际决策。只有 root 已据真实终态确定需要 partial 停止且原 keeper 仍活动时，真实 phase CLI 才是 `python3 -m control_runtime.owner finish --phase P --status partial`；不得抹去 pending、编造 closure_pending 或把 partial 改成 complete 来推动 finalization。

实际 keeper return、关闭 phase 和已结算成本均具备，且尚未存在 `final_disposition.json` 时，执行一次：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 physical_r9_2/campaign.py --finalize
```

它从真实 `closure_pending.json`、keeper return、所有 trial receipts/账本形成 `physical_r9_2/final_disposition.json`，并自动导出：

- `results/r9_2_epoch1/physical/cost.json`
- `results/r9_2_epoch1/physical/postroute.json`

若 keeper 已实际返回且原操作全部终结，但 controller 在写 `closure_pending.json` 前中断，则 `--finalize` 不能凭空工作。使用同一实际 campaign CLI 的 terminal-owner 分支读取已存在收据、生成 disposition；该分支不重开 phase 或启动 native：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 physical_r9_2/campaign.py \
  --contract physical_r9_2/control/frozen_contract.json
```

已存在 disposition 不再重复 `--finalize`。只在 disposition 已真实形成、投影写入中断时，使用现有派生 API 恢复 projection，不改科学源记录：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 - <<'PY'
from pathlib import Path
import json
from campaign import reporting_projection
root=Path('physical_r9_2')
load=lambda p:json.loads(p.read_bytes())
path=root/'final_disposition.json';value=load(path)
if value.get('terminal') is not True or value.get('unresolved_operations')!=[]:
    raise ValueError('Actual physical disposition is not terminal')
keeper=load(root/'control/owner/keeper_return.json')
receipts=[load(p) for p in sorted((root/'results/trials').glob('*.json'))]
print(reporting_projection(value['status'],receipts,keeper,final=True,disposition=path.resolve()))
PY
```

原生 `.v/.sdc/.def/.db` 导出及 original→最终物理网表证明已属于每次 worker 的预算流程；不要在 owner 结束后补跑无预算“export”工具。baseline-only、unqualified、budget-limited disposition 都保留其真实范围，不改写成 comparison_complete/signoff。

## 9. 离线分析、报告源与 private export

在新进程中从当前 R9 根导出新的离线快照；这里不会运行 EDA：

```bash
set -euo pipefail
cd /mnt/d/Cadence_projects/6693_genus_optim_R9_2/R9
export R9_EXECUTION_PROFILE=r9_2
export PYTHONPATH="$PWD/physical_r9_2:$PWD"

python3 analysis/build_results.py \
  --root . \
  --owner control/owner_r9_2_epoch1 \
  --contract control/frozen/r9_2_epoch1/contract.json \
  --output results/r9_2_epoch1/analysis/post_physical_20261029_r1 \
  --plots

python3 docs/r9_2_report_package/build_report.py \
  --snapshot results/r9_2_epoch1/analysis/post_physical_20261029_r1 \
  --contract control/frozen/r9_2_epoch1/contract.json \
  --output-dir docs/r9_2_report_package/post_physical_20261029_r1
```

这只生成 Markdown/model/figures；最终课程 PDF、proposal、presentation 仍由 root 使用实际终态更新并完成各自 marker/render/视觉检查，不能以报告构建通过替代原生 gate。

最后用独立 Windows PowerShell 进程作 private delivery；目标是新的 sibling，不公开、不提交、不发消息：

```powershell
Set-Location -LiteralPath 'D:\Cadence_projects\6693_genus_optim_R9_2\R9'
$env:R9_EXECUTION_PROFILE = 'r9_2'
& 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe' docs/package_delivery_r9_2.py --main-exec-returns control/r9_2_development/main_exec_returns.json --physical-disposition physical_r9_2/final_disposition.json --create 'D:\Cadence_projects\SHA256_R9_2_PROJECT_20261029_R1' --zip
```

packager 的目标必须直接位于源 repo 的同一父目录 `D:\Cadence_projects`，不能放进 `6693_PROJECT` 子目录。新版优先使用真实 `completion_owner.json`，**仅当它不存在**时才选同目录实际 `partial_owner.json`；已存在但无效、JSON 损坏或费用未最终结算的 completion 不会 fallback。两条路径共用原有 closed/cost/ID/ledger/实际 exec returns/pending guards，不伪造 completion，也不把 partial 包装成确认成功。已有目标/ZIP 会拒绝覆盖；保留并由 root 指定新的版本名。包装完成不提升任何科学状态，全部失败/未知/费用和外部许可依赖仍须保留。
