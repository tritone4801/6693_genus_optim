# R9 私有 Git 交付操作说明

实际执行更新：R9 内容提交 `be0b501fbbffe30ad1cca9c8b8b2f1b7dbe5b9b5` 已成功推送并由远端 ref 确认。仓库 private 属性和 push 权限已实时读取。实际日志及非秘密回执见 `private_content_publication_20261029.json`、`content_commit_20261029.log` 和 `content_push_20261029.log`。R1 独立 ZIP 与包内重放已完成；下文保留原准备时点的操作依据，不是当前未执行状态。后续记录提交与元数据刷新包不重跑原生实验。

本说明记录 2026-10-28 20:53 UTC 左右的本地只读观察，并准备主流程和物理流程真实结束后的一次交付。编写时未执行 `git add`、commit、push、EDA、测试、哈希审计或凭据读取。下面的写操作命令仅供最终交付时使用。

## 当前 Git 位置

| 项目 | 本地观察 |
|---|---|
| 仓库根 | `D:\Cadence_projects\6693_genus_optim` |
| 当前分支 | `work/r9-1-20261028` |
| 当前 HEAD | `ec6725e39dbabb1a3001ed3b541b8bfd24ee6950` |
| HEAD 标题 | `Import completed SHA256 three-method project and R7 baseline` |
| origin | `https://github.com/tritone4801/6693_genus_optim.git` |
| 本任务新增范围 | `R9/`，目前整体未跟踪，无已暂存文件 |

本次不切换分支、不重置 HEAD，也不改 remote。旧 R8/R7 依赖保留在已有仓库历史中；本次新增 commit 的路径范围限定为 R9。源文件中的绝对路径和原始收据身份不因发布而改写。

## 最终交付时点与内容

等实际主 keeper 关闭、主操作结算，以及物理流程给出真实 terminal disposition 后再收集最终版。使用已有记录，不重跑原生任务、测试或审计来完成发布：

- 主结果：`R9/results/epoch2/completion.json`、`completion_owner.json`、`R9/control/owner_r9_1_epoch2/keeper_return.json`。
- 物理结果：`R9/physical/final_disposition.json`，以及实际存在的 keeper、attempt、raw report 和 `R9/results/epoch2/physical/` 投影。blocked / baseline-only / partial 也可以交付，文字保持实际结果。
- 最后一个不可变分析快照、最终报告源及实际生成的 PDF、最终展示源和实际 PPTX；保留有意义的中期稿及其快照关联。
- 更新 `R9/PROJECT_STATE.json`、`DELIVERY_STATUS.json`、私有交付索引和 README，使其指向实际最终结果。不要把文件上传成功表述为研究目标或物理 sign-off 成功。

R9 的纳入范围如下：

| 范围 | 应保留的内容 |
|---|---|
| 根指导文件和 `config/` | 授权、任务/课程要求、策略、预算、原始/恢复 epoch 配置、源引用 |
| `golden/`、`rtl_tools/`、`native/`、`protocol/`、`tools/`、`runtime/`、`tests/`、`analysis/` | 实现、原始黄金 RTL、可重建入口和已写测试源码 |
| `control/`、`recovery/`、`validation/` | 两个冻结 epoch、原生产代码快照、旧 Q 失败、恢复授权、owner/phase/admission/terminal 记录和已保存验证结果 |
| `results/`、`runs/`、`reports/` | 每次尝试的实际日志、失败/超时/unknown、网表、SDC、proof、费用、映射摘要、分析快照，不能只选择通过的运行 |
| `physical/` 的本任务实现和结果 | adapter、worker、admission、payload、control runtime、复制的执行 runtime、proof、测试源码、输入准备、来源说明及实际原生结果 |
| `docs/` | proposal、机制说明、报告与展示的可编辑源/实际输出、出版说明及私有交付索引 |
| `work/` 中非工具/缓存的已有记录 | 本任务需要保留的开发输入、决策和已保存记录 |

排除课程原始 checkout、Git 元数据、凭据、许可文件/已安装工具、PDK 库内容及可重建缓存。工艺/课程来源只保留定位、版本和必要的已保存观察说明。原生设计网表、SDC、DEF 和报告属于实验结果；不要使用 `*.log`、`results/`、`runs/`、`*.json` 或 `control/` 这类排除规则隐藏证据。若后续工具数据库内打包了完整 PDK 内容，应把该数据库留在有权访问的私有本地包中，Git 中保留相应真实报告和外部来源说明。

## 忽略规则与精确 force-add 白名单

已经用 `git check-ignore -v` 和未跟踪文件列表核实：下列实现路径当前**没有命中忽略规则**，普通 `git add` 会纳入它们：

```text
R9/physical/worker.py
R9/physical/admission.py
R9/physical/campaign.py
R9/physical/execute.py
R9/physical/freeze.py
R9/physical/payload.py
R9/physical/prepare_inputs.py
R9/physical/settings_readback.py
R9/physical/control_runtime/owner.py
R9/physical/config/budget.json
R9/physical/runtime/src/genus_random/remote.py
R9/physical/adapter/run.tcl
R9/physical/tests/test_execution.py
R9/physical/source_references.json
R9/physical/prepared/baseline_20261028_v1/bundle/plan.json
```

实际排除项是：

| 规则来源 | 排除路径 |
|---|---|
| 仓库根 `.gitignore` | `__pycache__/`、`*.py[cod]`、`.pytest_cache/`、`.venv/`、`node_modules/`、系统缓存文件 |
| `R9/.gitignore` | `R9/work/tooling/`、`R9/work/test_tmp/`、两个课程 checkout、展示 `.build/` |
| `R9/physical/adapter/.gitignore` | adapter 的 `.test_tmp/`、`__pycache__/`，**没有忽略 adapter 源码** |

**当前精确 force-add 白名单为 `[]`，没有需要执行的 `git add -f`。** 不执行 `git add -f R9`、`git add -f R9/physical` 或 `git add -f R9/physical/adapter`。不能把课程 checkout 随整目录强制纳入。若最终时某个本任务文件因新规则被忽略，只对那个已经确定的文件路径重新检查并补入本说明的叶文件白名单，不扩大为目录或通配符。

## 发布前实时确认 private

现有依据为 `R9/control/development/project_remote_metadata.json`：仓库 `tritone4801/6693_genus_optim`、`private=true`、`visibility=private`、账户 `push=true`。这是保存的历史观察，不替代最终 push 前的实时确认。

本机当前没有可用的 `gh` 命令，Ubuntu-24.04 中也未发现它。本说明没有安装软件。已连接 GitHub 工具可提供只读请求，但本会话早先对这个 private 仓库返回过 404，因此它不是唯一必经路径：

```text
mcp__codex_apps__github_get_repo
{"repository_full_name":"tritone4801/6693_genus_optim"}
```

connector 返回 404 后，现有 `R9/recovery/read_project_remote_metadata.py` 已通过正常 Git 认证，在进程内存中访问确切仓库 API，并保存了上述 `private=true` 和 `permissions.push=true` 观察。这是本会话已验证的只读 fallback，最终可以沿用。该 helper 使用排他创建，并支持 `--output` 指定新文件；相对路径以 R9 为根。它会在读取认证信息前拒绝已存在的输出。实时复查保留旧观察，不删除或覆盖它。

在仓库根执行最终实时读取时，使用新的时间戳文件名：

```powershell
$r9MetadataPython = 'C:\Users\15031\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$r9MetadataStamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssZ')
& $r9MetadataPython R9/recovery/read_project_remote_metadata.py --output "control/development/project_remote_metadata_$r9MetadataStamp.json"
```

补齐参数时仅运行了本地 `--help`，没有提前进行这次最终网络读取。

确认返回的确切仓库身份及 `private=true` / `visibility=private`，并确认当前连接具备写入权限。也可在已登录的 GitHub 仓库页面查看实时 private 标记和设置；不能由 HTTPS/SSH 可连通或 push dry-run 推断仓库私有。正常认证在内存中使用凭据不等于展示秘密：credential 不得输出、落盘、复制进脚本或文档，也不单独显示 token、密码或 SSH 私钥。helper 仅保存非秘密仓库元数据；正常 Git push 继续使用已配置的凭据机制。

## 最终暂存、commit 和 push 命令

以下 PowerShell 命令从仓库根运行。先检查最终交付内容已准备好，且已有暂存区没有其他任务的内容；若当前分支/HEAD 已被其他授权工作改变，保留该状态并调整说明，不用 reset/checkout 恢复旧值。

```powershell
Set-Location -LiteralPath 'D:\Cadence_projects\6693_genus_optim'
git branch --show-current
git rev-parse HEAD
git remote get-url origin
git diff --cached --name-only
git status --short --branch
```

普通 R9 暂存范围加显式排除，继续尊重现有 `.gitignore`。这里只指定 R9，不使用仓库级 `git add .` / `-A`，也不使用 `-f`：

```powershell
$r9PublishPaths = @(
  'R9'
  ':(glob,exclude)R9/physical/course_flow_source/**'
  ':(glob,exclude)R9/physical/course_design_source/**'
  ':(glob,exclude)R9/work/tooling/**'
  ':(glob,exclude)R9/work/test_tmp/**'
  ':(glob,exclude)R9/docs/presentation_package/.build/**'
  ':(glob,exclude)R9/**/.git/**'
  ':(glob,exclude)R9/**/.ssh/**'
  ':(glob,exclude)R9/**/.aws/**'
  ':(glob,exclude)R9/**/.gnupg/**'
  ':(glob,exclude)R9/**/id_rsa'
  ':(glob,exclude)R9/**/id_ed25519'
  ':(glob,exclude)R9/**/id_ecdsa'
  ':(glob,exclude)R9/**/credentials'
  ':(glob,exclude)R9/**/credentials.json'
  ':(glob,exclude)R9/**/*.pem'
  ':(glob,exclude)R9/**/*.key'
  ':(glob,exclude)R9/**/*.p12'
  ':(glob,exclude)R9/**/*.lib'
  ':(glob,exclude)R9/**/*.lib.*'
  ':(glob,exclude)R9/**/*.lef'
  ':(glob,exclude)R9/**/*.lef.*'
  ':(glob,exclude)R9/**/*.tch'
  ':(glob,exclude)R9/**/*.oa'
  ':(glob,exclude)R9/**/*.qrc'
  ':(glob,exclude)R9/**/*.gds'
  ':(glob,exclude)R9/**/*.oas'
  ':(glob,exclude)R9/**/*.exe'
  ':(glob,exclude)R9/**/*.dll'
  ':(glob,exclude)R9/**/*.so'
  ':(glob,exclude)R9/**/*.pyd'
)
git add -- $r9PublishPaths
git diff --cached --name-only
git diff --cached --stat
```

这里的文件名/统计查看只确认将要提交的范围，不运行科学验证。应能看到 physical 实现、实际结果和最终文档，且所有 staged 路径都属于 R9。没有实际出现的最终报告或结果，不能在 commit 描述中声称存在。

完成上述范围检查及实时 private 确认后，在现有工作分支创建一个新 commit 并正常 push：

```powershell
git commit -m 'Deliver R9.1 implementation and actual experiment evidence'
git push -u origin HEAD:refs/heads/work/r9-1-20261028
```

不使用 force push、rebase、amend，不推送到 main，不自动合并或提交课程。若远端拒绝或网络结果不确定，保留返回信息，先确认远端分支的实际提交状态；不要把失败记为已发布。push 成功后可读取该精确分支确认提交位置：

```powershell
git ls-remote --heads origin refs/heads/work/r9-1-20261028
git status --short --branch
```

### 发布记录在真实动作之后更新

`R9/docs/PRIVATE_PACKAGE_INDEX.json` 当前的 `commit_performed` 和
`push_performed` 都是 `false`，本说明没有提前改成 `true`。
只有首个内容 commit 已创建、且首次 push 的远程分支已确认包含它以后，才把实际
动作时间、分支、内容 commit 和已观察到的远程结果记入发布记录。上传失败或结果
不确定时，`push_performed` 仍不能写为 true。

这份实际发布记录可以再形成一次仅含记录更新的小提交，并正常推送：

```powershell
# 先按真实首次发布结果编辑该 JSON，再执行以下两步；现在不执行。
git add -- R9/docs/PRIVATE_PACKAGE_INDEX.json
git commit -m 'Record actual R9.1 private publication'
git push origin HEAD:refs/heads/work/r9-1-20261028
git ls-remote --heads origin refs/heads/work/r9-1-20261028
```

最终交付消息使用最后一次远程 ref 实际返回的 commit。JSON 中可记录前一个
内容 commit；不要为了让提交文件包含“自身最终 commit”而递归 amend / 重写历史。
以上都属于主/物理流程结束后的同一次交付，不在当前准备阶段执行。

## 当前 R9 大文件与交付方式

只对本任务 R9 的拟交付范围读取了路径和 `stat` 字节数，跳过课程 checkout、工具安装、缓存和展示 `.build`，未读取文件内容或计算哈希。该时点有约 1,796 个文件、279,680,728 bytes；实验仍在写入，最终规模会变化。

**当前没有达到 40 MiB 的拟交付单文件。** GitHub 对超过 50 MiB 的文件给出 warning，对超过 100 MiB 的文件阻止普通 Git 上传。主代理已于 2026-10-28 核对 [GitHub 官方大文件文档](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)。当前没有本任务文件接近这些界限。最大文件仅供说明这一结论：

| 本任务路径 | 字节数 | MiB |
|---|---:|---:|
| `R9/runs/remote/r9_8e264167d86f_B_03_trial/native/electrical.tsv` | 7,171,385 | 6.839 |

本地大小检查没有枚举旧 R8/R7 大文件。最终只需对新增的 R9 实际输出复看文件大小；不进行内容/哈希审计。

当前文件可按普通 Git 提交。若后续物理数据库或完整包形成超限单文件，可采用以下交付方式，并保持所有失败证据：

- Git 中保留实现、说明、文本结果和明确的外部证据位置；用现有 `docs/package_delivery.py` 创建新的版本化本地兄弟包供私有交付。实际生成前仍按该脚本的真实主/物理结束条件执行。
- 对确实需要留在 Git 工作树的大文件，在 **首次 commit 前** 使用仓库可用的 Git LFS，且只登记该单文件或有限已知文件集合。先确认账户当前 LFS 额度与单文件限制；本说明没有配置 LFS，也不建议为本次工作改写历史。
- 完整 ZIP 或数据库可作为同一 private 仓库的私有 Release 附件，或放在已授权的私有文件交付位置。上传前确认目标私有属性和当时的单附件限制，记录文件名、字节数、版本和关联 commit。不要为了绕过 Git 限制丢弃日志、只交成功样本或把包改为公开。

未来若出现大文件，先确定属于可交付实验结果还是受限 PDK/安装内容。压缩或 LFS 不会改变其授权范围。当前没有需要另行上传的大文件。
