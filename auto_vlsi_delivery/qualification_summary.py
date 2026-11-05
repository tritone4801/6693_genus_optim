"""Publish retained gate evidence without rerunning tests or Cadence.

The summary distinguishes local software fixtures, native entry qualification,
the budget-only amendment, and unqualified physical preparation. It neither
requalifies a changed implementation nor accepts a formal campaign result.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def reference(path):
    path=Path(path).resolve()
    raw=path.read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def suite(path):
    xml=ET.parse(path).getroot()
    suites=list(xml.iter('testsuite'))
    counts={key:sum(int(value.get(key,0)) for value in (item.attrib for item in suites))
        for key in ('tests','errors','failures','skipped')}
    counts['reported_suite_time_s']=sum(float(item.get('time',0)) for item in suites)
    counts['testcases']=[dict(item.attrib) for item in xml.iter('testcase')]
    if counts['errors'] or counts['failures'] or counts['skipped']:
        raise ValueError('A selected successful qualification record contains failures/skips')
    return counts


def create(workspace,bridge_runs,destination):
    workspace,bridge_runs,destination=map(lambda p:Path(p).resolve(),(workspace,bridge_runs,destination))
    native=bridge_runs/'auto_vlsi_native_reentry_20261104_15'
    main=bridge_runs/'auto_vlsi_main_20261104_01'
    amendment=main/'budget_amendment_evidence_01/budget_amendment_8h_R1'
    checkout,terminal=read(native/'checkout_status05.json'),read(native/'terminal_snapshot.json')
    contract=read(main/'contract_description01.json')['protocol']
    budget,entry=read(amendment/'qualification_receipt.json'),read(amendment/'native_entry_recheck/entry_receipt.json')
    if (checkout['qualification_result']['status']!='QUALIFIED'
            or checkout['frozen_protocol']['status']!='FROZEN_QUALIFIED'
            or entry['status']!='QUALIFIED' or entry['catalog_sha256']!=contract['catalog']['sha256']
            or budget['status']!='QUALIFIED_BUDGET_AMENDMENT_ONLY'
            or not budget['original_start_and_elapsed_preserved']
            or not budget['no_new_eda_started_during_budget_qualification']):
        raise ValueError('Retained native/amendment qualification records disagree')
    matrices=[json.loads(line)['verdicts'] for line in terminal['controller_log_tail'].splitlines()
        if line.startswith('{') and json.loads(line).get('current_state')=='RETAINED_NATIVE_MATRIX_REQUALIFIED']
    if len(matrices)!=1 or len(matrices[0])!=12:
        raise ValueError('The retained native matrix record is missing or ambiguous')
    matrix=matrices[0]
    if sorted(matrix.values())!=sorted(['PASS_PROVEN']*3+['NEQ']*6+['UNKNOWN']*3):
        raise ValueError('The retained deliberate-case outcomes differ')
    runs=[('core',workspace/'auto_vlsi/evidence/software_qualification_16/local_software_tests.xml',
            'Linux WSL software and harmless subprocess fault fixtures; no native proof or synthesis'),
        ('budget_remote',amendment/'software_tests.xml','Budget-only source/clock/authority fixtures on cadpc12; no new EDA'),
        ('budget_local',workspace/'auto_vlsi/evidence/budget_amendment_software_02/software_tests.xml',
            'Local budget-only fixtures; same suite as the separate remote run'),
        ('physical_parser',workspace/'auto_vlsi/evidence/physical_parser_software_02.xml',
            'Physical report parser/readback fixtures; not native Innovus qualification'),
        ('postlock',workspace/'auto_vlsi/evidence/postlock_software_05.xml',
            'Anytime, geometry, generic scope and failure-report fixtures; not native physical qualification'),
        ('sha_identity_and_archived_parser',workspace/'auto_vlsi/evidence/sha_archived_parser_regression_03.xml',
            'Historical SHA identity/archived-parser regression; not AES PPA or proof history')]
    summaries=[dict(label=label,source=reference(path),scope=scope,**suite(path)) for label,path,scope in runs]
    by_label={item['label']:item for item in summaries}
    execution=read(workspace/'auto_vlsi/evidence/software_qualification_16/execution.json')
    if (by_label['core']['tests']!=entry['software_tests'] or execution['exit_code']!=0
            or reference(runs[0][1])['sha256']!=execution['xml']['sha256']
            or reference(amendment/'software_tests.xml')['sha256']!=budget['software_tests']['sha256']):
        raise ValueError('Software command/XML identities disagree with the retained receipts')
    destination.mkdir(parents=True,exist_ok=False)
    copies=[]
    def retain(source,name):
        target=destination/'evidence'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
        copies.append({'original':reference(source),'copy':str(target.relative_to(destination)),
                       'sha256':reference(target)['sha256']})
    for label,path,_ in runs:
        retain(path,Path(label)/path.name)
    for source,name in [
            (native/'checkout_status05.json','native/checkout_status05.json'),
            (native/'terminal_snapshot.json','native/terminal_snapshot.json'),
            (amendment/'qualification_receipt.json','budget/qualification_receipt.json'),
            (amendment/'native_entry_recheck/entry_receipt.json','budget/native_entry_receipt.json'),
            (amendment/'amendment.json','budget/amendment.json'),
            (amendment/'runtime_manifest.json','budget/runtime_manifest.json'),
            (workspace/'auto_vlsi/evidence/software_qualification_16/execution.json','core/execution.json'),
            (workspace/'auto_vlsi/evidence/software_qualification_16/pytest.log','core/pytest.log'),
            (workspace/'auto_vlsi/evidence/budget_amendment_software_02/software_tests.log','budget_local/software_tests.log'),
            (main/'qualification_costs01.json','qualification_costs.json'),
            (native/'report_export_software_check01.json','report_export_software_check.json')]:
        retain(source,name)
    costs=read(main/'qualification_costs01.json')
    report={'schema_version':'auto_vlsi.qualification_handoff.v1',
        'status':'RETAINED_NATIVE_AND_BUDGET_QUALIFICATION_DOCUMENTED',
        'native_result':checkout['qualification_result'],'frozen_protocol':checkout['frozen_protocol'],
        'catalog_sha256':entry['catalog_sha256'],'native_scope':entry['scope'],
        'native_matrix':matrix,'integrated_contexts':checkout['contexts'],
        'software_runs':summaries,'core_software_environment':execution['source_environment'],
        'core_software_command':execution['argv'],'native_resource_profile':contract['resource_profile'],
        'genus_build':contract['genus_profile']['tool']['build'],'lec_build':contract['proof_profile']['tool']['build'],
        'native_python':contract['python'],'qualified_recipes':contract['qualified_recipes'],
        'budget_amendment':budget,'retained_qualification_cost_totals':costs['totals'],
        'scope':'Existing qualification evidence only; no EDA, tests, new main acceptance or native physical qualification',
        'complete_native_raw_tree_embedded_in_this_appendix':False,'source_copies':copies}
    (destination/'qualification_summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    with (destination/'software_tests.csv').open('x',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=['run','classname','name','file','line','time'])
        writer.writeheader()
        for item in summaries:
            for case in item['testcases']:
                writer.writerow({'run':item['label'],**{name:case.get(name,'') for name in ('classname','name','file','line','time')}})
    profile=contract['resource_profile']
    lines=['AUTO_VLSI qualification evidence report','',
        'Scope: retained implementation/native-entry and budget-amendment evidence. This is not the final main, fresh-confirmation or physical report.',
        'This export ran no tests or Cadence and changed no native source, history, cache or clock. Full native qualification 13/15 raw trees are not embedded in this appendix; use the separately collected completed native evidence.','',
        'Native entry 15: QUALIFIED. Frozen protocol: FROZEN_QUALIFIED.',
        'Catalog SHA-256: '+entry['catalog_sha256'],
        'Native authority scope: '+entry['scope'],
        'Genus '+report['genus_build']+'; Conformal '+report['lec_build']+'; Python '+contract['python']['version'],
        'Qualified efforts: '+', '.join(contract['qualified_recipes']),'',
        'SOFTWARE RECORDS (per run; repeated suites are not unique new tests)']
    lines += [f"- {item['label']}: {item['tests']} tests, {item['failures']} failures, {item['errors']} errors, {item['skipped']} skipped; {item['reported_suite_time_s']:.3f} reported suite seconds. {item['scope']}" for item in summaries]
    lines += ['', 'Core software command: '+' '.join(execution['argv']),
        'Core software environment: '+json.dumps(execution['source_environment'],sort_keys=True),
        f"The WSL software parent allowed {len(execution['source_environment']['affinity'])} logical CPUs in its affinity. This is not evidence of that many concurrent CPUs used. It is separate from native cadpc12 confinement.", '',
        'NATIVE DELIBERATE CASES (native 13 raw inputs rederived and independently consumed by native 15)']
    lines += ['- '+name+': '+verdict for name,verdict in sorted(matrix.items())]
    lines += ['', 'The three UNKNOWN cases are conservative setup/coverage rejections, not completed NEQ proofs.',
        'Both fresh integrated qualification trials were independently ELIGIBLE with complete C2; baseline C1 uses exact source/elaboration identity and is not a native solver invocation.',
        'Qualification PPA and full-target proofs do not enter the formal main history. Full input, command, coverage and raw-proof identities are referenced by the native entry receipts.','',
        'EIGHT-HOUR AMENDMENT',
        'The original running main was extended from 18,000 to 28,800 seconds with its original UTC/boottime start, elapsed time, database, accepted baseline and pending action preserved.',
        'The source-bound budget suite passed locally and remotely. The unchanged complete native entry was rechecked without starting new EDA.',
        'The old frozen protocol/context and receipts remain historical inputs beside the qualified supplement; only the compound authority defines the effective eight-hour main.','',
        'NATIVE RESOURCES (declared and separately qualified)',
        f"Host {profile['host']}; serial lane {profile['lane_masks'][0]}; helper pool {profile['cpu_pool']}. One selected hardware thread per physical core; shared host, no exclusivity claim.",
        f"Aggregate soft memory {profile['memory_soft_bytes']} bytes; system available-memory reserve {profile['system_reserve_bytes']} bytes."]
    lines += [f"- {name}: cap {value['cap_s']} s; sampled RSS-sum stop bound {value['memory_bound_bytes']} bytes." for name,value in profile['stage_profiles'].items()]
    lines += ['', 'Stop bounds are conservative engineering limits, not calibrated completion probabilities or hard instantaneous memory enforcement.','',
        'ADDITIONAL RETAINED QUALIFICATION COSTS',
        f"{len(costs['stages'])} terminal stage receipts: "+json.dumps(costs['terminal_state_counts'],sort_keys=True)]
    lines += [f"- {name}: measured subtotal {value['measured_sum']:.6f} s; missing counter in {value['missing_counter_rows']} rows." for name,value in costs['totals'].items()]
    lines += ['', 'Stage service sums are not total project elapsed time. These receipts include unsuccessful attempts. Software development, installation, transport and other unmeasured setup/admin/query work are not a complete measured total.','',
        'LIMITS',
        'Physical parser, geometry and failure fixtures establish software behavior only. Native Innovus qualification, matched physical measurements and their proofs require their separate actual execution records.',
        'This appendix records entry qualification. The sealed main, complete deterministic policy replay, fixed fresh 2x2 and actual best-effort matched physical outcome are reported separately in the final experiment report.',
        'No complete protected technology files, credentials, private keys or licensed tool binaries are included.','']
    (destination/'QUALIFICATION_REPORT.txt').write_text('\n'.join(lines),encoding='utf-8')
    outputs=[reference(path)|{'logical_path':str(path.relative_to(destination))} for path in sorted(destination.rglob('*')) if path.is_file()]
    (destination/'manifest.json').write_text(json.dumps({'schema_version':'auto_vlsi.qualification_handoff_manifest.v1',
        'generator':reference(__file__),'outputs':outputs,'native_tools_run':0,'tests_run':0},indent=2)+'\n',encoding='utf-8')
    return {'status':report['status'],'software_runs':len(summaries),'native_cases':len(matrix),'output':str(destination)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--workspace',required=True);parser.add_argument('--bridge-runs',required=True);parser.add_argument('--out',required=True)
    args=parser.parse_args()
    print(json.dumps(create(args.workspace,args.bridge_runs,args.out),sort_keys=True))
