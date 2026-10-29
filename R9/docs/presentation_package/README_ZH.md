# R9.1 最终课程演示包

当前最终文件为 `output/R9_1_Course_Presentation_final_epoch2_r1.pptx`。13 页、16:9，文本、10 张原生表格与全部逐页讲稿可编辑；旧版保留。明确结果快照为 `R9/results/epoch2/analysis/20261029T001143.079879Z`。

主实验已关闭：五次 B、18 次 E 和四次 C 均终止，26 次合格 PPA。最小 baseline 1304.25390，最大 winner 1303.56864，确认收益 0.0525404%，未达到 1%。物理 baseline 在导入阶段因 TCLCMD-981 / write_sdc 失败，winner/repeat 未启动，物理 owner 与费用均终结；H4 未评估。

最终版的七个改变页面（1/7/8/10/11/12/13）已逐页查看；其余页面与已全页查看的 r10b 渲染像素一致。13 页数量、10 张表格、字体、包结构和几何检查通过，最终 PPTX 已回读渲染。此验证未在原生 PowerPoint 中执行。

## 数据与可编辑源文件

- `source/derive_content.py` 只读取明确指定的分析快照。数值来自
  `trial_results.csv`、`mapping_classes.csv`、`cost_breakdown.csv` 和
  `evidence_index.json`。它不扫描“最新”目录，也不读取仍变化的 live trial 数据。
- `source/deck_template.json` 保留课程叙述、版式内容和固定方法说明。
  结果表、当前状态、成本和确认值由脚本生成，不在模板中人工填写。
- `source/result_slides.py` 从所选快照及其冻结 catalog 生成 16 格组合表、
  三配方交叉表和经过物理来源接纳的结果页。每格包括全部可比 B/E/C 尝试；
  有 pending 或不合格尝试时数值为 N/A。未运行物理结果保持 unknown。
- `source/build_deck.mjs` 使用 bundled `@oai/artifact-tool` 导出并验证本地 PPTX。
- `source/versions/<revision>/` 保存该版本的 `deck_content.json`、完整可编辑
  `deck_editable.json` 和 `speaker_notes.md`。新版本不会覆盖已有版本目录或 PPTX。
- `source/deck_content.json`、`deck_editable.json` 和 `speaker_notes.md` 是最后一次
  成功构建的便捷副本。`current_version.json` 记录对应版本和明确快照。
- `.build/<revision>/` 保存草稿、验证回执和最终 PPTX 回读后的逐页渲染。
  这是可重建的本地临时材料，不是实验结果，也不进入私有交付包。

MME / MMM 机制页来自 `docs/OBSERVED_MECHANISMS_R9_1.md` 和
`docs/mechanism_data/B01_B02_observations.json`。脚本要求这两次控制已出现在
所选快照的合格记录中，且观察记录中的 leaf/netlist/path 引用与快照一致，才显示该页。
它解释精确的 K[5] 门组合和已保存的路径差异，不将映射统计用作 LEC 证明。

`current_results` 完全派生，不再作为人工数字交接区。缺失值为 `null` / unknown。
baseline selection 与最终收益资格分开。只有已发布的 completion 记录满足关闭、
无 pending、费用终结和原始字节检查条件，才显示确认面积和保守收益。
旧 epoch 的两次 Q 和修复等待时间保留在继承 owner 区间内，不重复相加。

## 更新命令

先按正常分析入口生成一个新的、不可变的 `results/epoch2/analysis/<timestamp>`
快照。演示构建器本身不会运行 EDA、创建 owner 或更新分析快照。
在 PowerShell 中运行以下命令。`--snapshot` 必须给出明确目录，`--revision`
必须使用从未使用的新名称。

```powershell
& 'C:/Users/15031/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe' `
  'D:/Cadence_projects/6693_genus_optim/R9/docs/presentation_package/source/build_deck.mjs' `
  --snapshot 'D:/Cadence_projects/6693_genus_optim/R9/results/epoch2/analysis/20261029T001143.079879Z' `
  --revision 'NEW_UNUSED_REVISION' --final
```

最终版已经使用 `--final` 生成。该标志在 owner 仍运行、有未结操作，或缺少已发布费用终结决定时拒绝；不会把 partial / failed / no-gain 改写为成功。已有 `final_epoch2_r1` 不能覆盖，重建须使用新 revision。

可用 `R9_PRESENTATION_RUNTIME` 和 `R9_PRESENTATION_SKILL` 指向对应 bundled
依赖和 Presentations 技能。字体沿用 Arial。构建器需要本地输出目录写权限；
受限 Windows 环境中的 finalizer 硬链接步骤可能需要进程权限放行。

## 已检查的边界

七项离线数据测试覆盖实际 B04/B05 值、早期快照 B05 unknown、E01 pending、历史 Q
分离、完整组合表、HHE 实际交叉值、快照范围、机制引用绑定和拒绝将运行中快照标为最终版。
日志为 `validation/presentation_snapshot_results_tests_20261028.log`。
r10b 已通过 13 页数量、10 张原生表格、字体、包结构及几何检查，最终文件全部回读渲染；
r10a 全 13 页逐页检查，r10b 仅改变的第 1/5 页重新查看，其余渲染未变。
r10 的受限进程最终硬链接失败，失败草稿保留；r10a/r10b 使用允许该 Windows 操作的进程完成。
未在原生 PowerPoint 中检查，也没有上传、课程提交或运行任何新的原生 EDA。

最终终态的七项离线展示数据测试通过，日志为 `validation/presentation_terminal_snapshot_tests_20261029.log`。未运行新 EDA、上传或课程提交。
