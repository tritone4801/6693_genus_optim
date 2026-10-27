"""Summarize only observed C1 model semantics; never infer qualification."""
from pathlib import Path
import csv,hashlib,json,re,sys,time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from genus_random.ledger import atomic_json
from genus_random.closure_budget import ClosureBudget
R=ROOT/'repair/closure_20261024_r1'; Q=R/'qualification'
budget=ClosureBudget(R); phase=budget.active('C1')
current=json.loads((Q/'current_profile.json').read_text())
native=ROOT/'runs/remote/closure_c1_tiny_current_001'
report=(native/'current_ple.rpt').read_text()
tables=re.findall(r'-{30,}\n(.*?)(?=\n\n)',report,re.S)
assert len(tables)==3
def rows(text):
    out={}
    for line in text.splitlines():
        m=re.match(r'(\w+)\s+([VH])\s+([\d.]+)\s+([\d.]+)(\s+\*\*)?',line)
        if m:out[m[1]]={'direction':m[2],'utilization':m[3],'value':m[4],'dropped':bool(m[5])}
    return out
caps,res,geom=map(rows,tables)
assert len(caps)==len(res)==len(geom)==10
layers=[]
for d in current['layers']:
    lef=d['lef_layer']; rc=d['cap_table_name'];c=caps[rc];r=res[rc];g=geom[lef]
    layers.append({'profile_id':'parent_current','lef_layer':lef,'qrc_layer':rc,
        'physical_role':'Pad special layer; not ordinary M9' if lef=='Pad' else 'LEF routing '+lef,
        'lef_width_um':g['value'],'qrc_min_width_um':{'LISD':0.1,'M1':0.072,'M2':0.072,'M3':0.072,'M4':0.096,'M5':0.096,'M6':0.128,'M7':0.128,'M8':0.16,'M9':0.16}[rc],
        'qrc_min_width_basis':'PHYS-25 explicit mismatch for LISD/M3/M5/M7/M9; same-width other rows inferred from absence of mismatched-width message, not an independent QRC query',
        'geometry_scale':'paired 4x collateral; no additional scaling',
        'effective_direction':c['direction'],'effective_utilization':c['utilization'],
        'resistance_ohm_per_micron':r['value'],'capacitance_pF_per_micron':c['value'],
        'participation':'excluded_width_threshold' if c['dropped'] else ('zero_utilization' if float(c['utilization'])==0 else 'included'),
        'exclusion_reason':'assigned LEF width 8 exceeds native threshold 2' if c['dropped'] else ('native first-layer utilization 0' if float(c['utilization'])==0 else ''),
        'mapping_verified_as_observed':True,'mapping_qualified_as_correct':False,
        'evidence_source':'runs/remote/closure_c1_load_current_001/stdout.log; runs/remote/closure_c1_tiny_current_001/current_ple.rpt'})
# Do not fabricate widths which were not explicitly printed by native QRC diagnostics.
for d in layers:
    if d['qrc_layer'] not in {'LISD','M3','M5','M7','M9'}:
        d['qrc_min_width_um']=None;d['qrc_min_width_basis']='not directly reported by supported native query; not inferred'
    else:d['qrc_min_width_basis']='explicit PHYS-25 native diagnostic'
with (Q/'effective_layer_map.tsv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=list(layers[0]),delimiter='\t');w.writeheader();w.writerows(layers)
paths=['installed_doc_search.json','installed_mapping_docs.json','layer_attribute_semantics.json',
       'mapping_examples_search.json','public_semantics.md','genus_mapping_grammar_gap.md']
evidence=[]
for p in [Q/x for x in paths]+[native/'current_ple.rpt',native/'input_files_before.json',native/'input_files_after.json',ROOT/'runs/remote/closure_c1_load_current_001/stdout.log']:
    evidence.append({'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
attempts=[]
for op in ['closure_c1_load_current_001','closure_c1_tiny_current_001']:
    p=ROOT/'runs/remote_control'/op/'execution.json';a=json.loads(p.read_text())
    attempts.append({'operation_id':op,'status':a['execution_status'],'terminal':a['terminal'],
                     'wall_s':a['elapsed_s'],'cpu_s':a.get('cpu_seconds'),'receipt':p.relative_to(ROOT).as_posix()})
parent=json.loads((R/'parent.json').read_text())
qualification={'schema':'closure_technology_qualification_v1','status':'unresolved',
    'observed_utc':time.time(),'experiment_id':parent['original_protocol'],
    'physical_model_id':'parent_'+parent['experiment_hash'][:16]+'_unqualified',
    'parent_physical_model_id':'parent_'+parent['experiment_hash'][:16]+'_unqualified',
    'new_physical_model_created':False,'tool_version':'21.16-s062_1',
    'config_path_and_hash':[{'path':f'repair/closure_20261024_r1/taskpack/config/{p.name}','sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted((R/'taskpack/config').glob('*.json'))],
    'input_hashes_and_load_order':current['input_files'],
    'native_units':{'geometry':'micron, 4x collateral','R_per_length':'ohm/micron','C_per_length':'pF/micron'},
    'layer_semantics_verified':False,'effective_rc_verified':False,'current_effective_mapping_observed':True,
    'reason':'Native cap_table_name readback confirms index-shift LEF/QRC association; no installed-version documented mapping-file grammar or special-layer omission semantics recovered.',
    'remaining_warnings_and_dispositions':[{'id':'PHYS-25','disposition':'unresolved layer mismatch; no arbitrary shrink factor applied'},
       {'id':'PLE_M9_width_exclusion','disposition':'M9 RC inherits Pad width8; ordinary M9 LEF width0.16; cannot qualify correctness'},
       {'id':'load_only_TUI-10','disposition':'resolved for observation by frozen tiny elaboration; no full SHA256 synthesis'}],
    'native_evidence_paths_and_hashes':evidence,'attempt_statuses':attempts,
    'phase_budget_and_usage':{'phase_id':'C1','allowance_s':3600,'started_utc':phase['started_utc'],
        'original_deadline_utc':phase['original_deadline_utc'],'measured_asof_s':time.time()-phase['started_utc'],
        'native_wall_nested_s':sum(a['wall_s'] for a in attempts),'native_cpu_seconds':sum(a['cpu_s'] or 0 for a in attempts),
        'load_only_launches':1,'tiny_launches':1,'candidate_launches':0},
    'experiment_history_reuse_policy':'Preserve V1 original bytes and curves; all PPA claims remain conditional on unresolved model.',
    'search_enabled':False,'baseline_admission':'not_run_model_unresolved',
    'unresolved_questions':['Genus21.16 supported mapping-file grammar','Documented treatment of QRC LISD absent from LEF and LEF Pad absent from QRC','Native corrected layer RC association and inclusion readback'],
    'minimum_external_information':'Vendor or installed Genus21.16 example specifying map syntax and unmapped special-layer behavior; then a separately authorized bounded candidate probe.'}
atomic_json(Q/'technology_qualification.json',qualification)
atomic_json(Q/'tool_capabilities.json',{'tool_version':'21.16-s062_1','mapping_attribute_supported':True,'mapping_file_grammar_qualified':False,
 'cap_table_name':'read-only native layer association','report_ple_requires_elaborated_design':True,'evidence':evidence})
atomic_json(Q/'candidate_profile.json',{'status':'not_launched','reason':'No documented Genus-specific grammar and special-layer semantics; candidate prerequisite not met'})
atomic_json(Q/'physical_model_diff.json',{'status':'no_candidate_qualified','effective_current_mapping':'observed mismatch','equivalent':False,'revised_qualified':False,'historical_PPA_not_blanket_declared_wrong':True})
atomic_json(R/'assessments/recampaign_admission.json',{'search_enabled':False,'technology_qualification_status':'unresolved','baseline_admission':'not_run_model_unresolved','reason':qualification['reason']})
(Q/'PLE_QUALIFICATION.md').write_text('''# PLE资格结论：unresolved\n\n两次原生诊断均完成：原配置加载和冻结微型RTL elaboration。原生 cap_table_name 明确显示 M1→LISD、M2→M1、…、Pad→M9。report_ple 同时显示 M9 的 RC 行因继承 Pad 的 width 8 被排除。保留配套4×输入、原Liberty时序、1ns约束；未修改PDK或任意缩放。\n\n安装版证实 extract_rc_lef_tech_file_map 属性及 LEF→map→QRC 顺序，但尚未取得该版本映射文件语法与未匹配 LISD/Pad 的处理规则。因此没有用其他Cadence工具的语法猜测候选，也没有资格通过的修正模型。旧PPA属于受限历史，不能推广为已确认物理模型下的优化结论；这不否定已保留的RTL功能和逻辑等价证据。\n\n细节见 technology_qualification.json、effective_layer_map.tsv、public_semantics.md、genus_mapping_grammar_gap.md 和完整原生日志。C3不增加无目的完整综合；随机搜索关闭。继续软件和交付闭环。\n''',encoding='utf-8')
print(json.dumps({'status':qualification['status'],'attempts':attempts,'search_enabled':False}))
