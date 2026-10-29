"""Compact H1 prose gated by the supplied snapshot, never by later live status."""
import hashlib
import json
import math
from pathlib import Path
import re

from research_figures import feasible, truth

B01='r9_8e264167d86f_B_01'
B02='r9_8e264167d86f_B_02'
E01='r9_8e264167d86f_E_01'
E05='r9_8e264167d86f_E_05'
E02='r9_8e264167d86f_E_02'
E03='r9_8e264167d86f_E_03'
E13='r9_8e264167d86f_E_13'
E17='r9_8e264167d86f_E_17'
E18='r9_8e264167d86f_E_18'


def file_ref(path):
    return {'path':str(path.resolve()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'bytes':path.stat().st_size}


def build_mechanism_notes(index, rows, root):
    root=Path(root);epoch=index.get('current_epoch_id')
    accepted={r['run_id']:r for r in rows if r.get('epoch_id')==epoch and
              truth(r.get('eligible_current_epoch')) and not truth(r.get('historical')) and feasible(r)}
    refs={r['path'].replace('\\','/'):r for r in index.get('inputs',[])}
    result={'markdown':'','paragraphs':[],'input_files':[],'native_sources':[],
            'covered_run_ids':[],'snapshot_at':index.get('snapshot_at'),'completion_claim':False}

    def load_bound(relative, run_keys):
        # Call only after all relevant IDs are accepted in this snapshot. Thus
        # an earlier snapshot never even reads a later observation document.
        path=root/relative;data=json.loads(path.read_text(encoding='utf-8-sig'))
        bound=[]
        for key,run_id in run_keys.items():
            saved=data['runs'][key];row=accepted[run_id]
            if saved['run_id']!=run_id or not math.isclose(saved['area'],float(row['area_library_area']),abs_tol=1e-6):
                raise ValueError('Mechanism notes differ from snapshot measurement')
            for source in saved['sources']:
                ref=refs.get(source['path'].replace('\\','/'))
                if not ref or ref.get('binding_verified') is not True or ref['sha256']!=source['sha256']:
                    raise ValueError('Snapshot does not bind the mechanism source: '+source['path'])
                actual=root/source['path']
                if hashlib.sha256(actual.read_bytes()).hexdigest()!=source['sha256']:
                    raise ValueError('Retained mechanism source changed')
                bound.append(ref)
        result['input_files'].append(file_ref(path));result['native_sources'].extend(bound)
        return data

    if {B01,B02}.issubset(accepted):
        data=load_bound('docs/mechanism_data/B01_B02_observations.json',{'01':B01,'02':B02})
        a,b=data['runs']['01'],data['runs']['02'];connections=data['constant_module_connections']
        if (connections['shared_instances']!=397 or connections['shared_instance_cell_or_port_changes'] or
            len(connections['removed'])!=2 or len(connections['added'])!=1):
            raise ValueError('K[5] observation is not the established local connection change')
        saving=a['buckets']['constants']['area']-b['buckets']['constants']['area']
        total=a['area']-b['area']
        result['paragraphs'].append(
            f'In original-RTL controls B01/MMM and B02/MME, only final optimization effort changes. '
            f'MME reduces area by {total:.5f} library_area. A traced K[5] cone combines AND2x2 plus '
            f'NAND4xp25 into one NAND5xp2 with the same five inputs, saving {saving:.5f}; '
            'all 397 other constant-module instances retain identical types and port connections. '
            'Wrapper area and the 1,806 flip-flop count are unchanged. This local connectivity evidence explains '
            'part of the total change, not the remaining core redistribution or a confirmed gain.')
        result['covered_run_ids'].extend([B01,B02])

    if {B02,E01}.issubset(accepted):
        data=load_bound('docs/mechanism_data/B02_E01/observations.json',{'baseline':B02,'candidate':E01})
        a,b=data['runs']['baseline'],data['runs']['candidate']
        if (a['variant_id'],a['recipe_id'],b['variant_id'],b['recipe_id'])!=('original','MME','bool_factored','MME'):
            raise ValueError('Pilot observation identities differ')
        examples_path=root/'docs/mechanism_data/B02_E01/boolean_bit_examples.json'
        examples=json.loads(examples_path.read_text())
        for key in ('B_02','E_01'):
            example=examples['runs'][key]
            ch=example['Ch_cells_directly_joining_all_three_named_bit_inputs']
            maj=example['Maj_cells_directly_joining_all_three_named_bit_inputs']
            if not (set(ch)==set(maj)=={str(i) for i in range(32)} and
                    all(v['cell']=='AO22x1_ASAP7_75t_L' for v in ch.values()) and
                    all(v['cell']=='MAJx2_ASAP7_75t_L' for v in maj.values())):
                raise ValueError('Boolean mapping example lacks all declared bit observations')
            gate,inverter=example['ch9'];ports=gate['ports']
            if not (ports['A1']==inverter['ports']['Y'] and inverter['ports']['A']=='e_reg[9]'
                    and ports['A2']=='g_reg[9]' and ports['B1']=='e_reg[9]' and ports['B2']=='f_reg[9]'
                    and math.isclose(inverter['area_library_area'],.04374,abs_tol=1e-9)):
                raise ValueError('Bit-9 connection/area example differs')
        if examples['runs']['B_02']['ch9'][1]['cell']==examples['runs']['E_01']['ch9'][1]['cell']:
            raise ValueError('Bit-9 inverter variant comparison differs')
        result['input_files'].append(file_ref(examples_path))
        delta=b['area']-a['area'];percentage=delta/a['area']*100
        result['paragraphs'].append(
            f'Pilot E01/bool_factored under MME is larger than B02: {b["area"]:.5f} versus '
            f'{a["area"]:.5f} ({delta:+.5f}, {percentage:+.5f}%). Both use 32 directly connected '
            'AO22 Ch cells and 32 MAJx2 majority cells; traced bit 9 retains the same Boolean cell forms '
            'with a different inverter drive variant of equal area. Most net area increase lies in '
            'the remapped constant decoder, whose RTL is unchanged. The reported worst endpoint moves '
            'from e_reg[31] to a_reg[31], with zero slack in both; 935.0/935.2 ps required times reflect '
            'different setup arcs. This single feasible pilot supplies no area benefit, causal attribution, '
            'or final confirmation.')
        result['covered_run_ids'].extend([B02,E01])

    arithmetic=[];local_pairs=[]
    for run_id,label,variant,keys,pair in (
            (E02,'E02','t1_balanced',('B_02','E_02'),'h+Ch in E02'),
            (E03,'E03','w_balanced',('baseline','candidate'),'w9+w0 in E03')):
        if not {B02,run_id}.issubset(accepted):
            continue
        directory='docs/mechanism_data/B02_'+label
        data=load_bound(directory+'/observations.json',{'baseline':B02,'candidate':run_id})
        a,b=data['runs']['baseline'],data['runs']['candidate']
        if ((a['variant_id'],a['recipe_id'],b['variant_id'],b['recipe_id'])!=('original','MME',variant,'MME')
                or a['dff_count']!=1806 or b['dff_count']!=1806
                or not math.isclose(a['dff_area'],b['dff_area'],abs_tol=1e-9)):
            raise ValueError('Arithmetic pilot identities or register observations differ')
        examples_path=root/directory/'arithmetic_examples.json'
        examples=json.loads(examples_path.read_text())
        # Check the compact local examples against the already snapshot-bound
        # raw netlists, without reconstructing or comparing entire adder trees.
        for saved,key in zip((a,b),keys):
            source=next(s for s in saved['sources'] if s['path'].endswith('/native/final.v'))
            raw=(root/source['path']).read_text()
            body=re.search(r'(?ms)^module\s+sha256_core\s*\(.*?^endmodule',raw).group()
            for cell in examples['runs'][key]['cells']:
                name=cell['instance'].removeprefix('core/')
                matches=re.findall(r'\b'+re.escape(cell['cell'])+r'\s+'+re.escape(name)+r'\s*\((.*?)\);',body,re.S)
                if len(matches)!=1:
                    raise ValueError('Arithmetic example cell absent from bound netlist')
                ports={k:' '.join(v.split()) for k,v in re.findall(r'\.(\w+)\s*\(\s*([^()]+?)\s*\)',matches[0])}
                if ports!=cell['ports']:
                    raise ValueError('Arithmetic example ports differ from bound netlist')
        result['input_files'].append(file_ref(examples_path))
        delta=b['area']-a['area']
        arithmetic.append(f'{label}/{variant} increases area by {delta:.5f} ({delta/a["area"]*100:.5f}%)')
        local_pairs.append(pair);result['covered_run_ids'].extend([B02,run_id])
    if arithmetic:
        result['paragraphs'].append(
            'Under MME, '+'; '.join(arithmetic)+' versus B02, with 1,806 flip-flops unchanged. '
            'Traced low-bit connections pair '+' and '.join(local_pairs)+', so the rewritten parentheses '
            'are not preserved literally in these local cones. These partial observations show synthesis '
            'reassociation, not identical complete 32-bit adder trees or causal area attribution. '
            'They establish no area benefit or final confirmation.')
    if {B02,E13}.issubset(accepted):
        data=load_bound('docs/mechanism_data/B02_E13/observations.json',{'baseline':B02,'candidate':E13})
        a,b=data['runs']['baseline'],data['runs']['candidate']
        wrapper=data['module_connectivity_comparison']['sha256']
        if (b['variant_id']!='combo_t1_w0_b1_d1' or b['recipe_id']!='MME'
                or a['dff_count']!=1806 or b['dff_count']!=1806
                or wrapper['baseline_instances']!=2146 or wrapper['candidate_instances']!=2146
                or wrapper['same_named_instance_equal_cell_and_ports']!=2146):
            raise ValueError('E13 source roles or wrapper correspondence differ')
        examples_path=root/'docs/mechanism_data/B02_E13/path_examples.json'
        examples=json.loads(examples_path.read_text())
        source=next(s for s in b['sources'] if s['path'].endswith('/native/final.v'))
        raw=(root/source['path']).read_text()
        body=re.search(r'(?ms)^module\s+sha256_core\s*\(.*?^endmodule',raw).group()
        if examples['run_id']!=E13 or len(examples['cells'])!=4:
            raise ValueError('E13 path examples have a different scope')
        for cell in examples['cells']:
            name=cell['instance'].removeprefix('core/')
            matches=re.findall(r'\b'+re.escape(cell['cell'])+r'\s+'+re.escape(name)+r'\s*\((.*?)\);',body,re.S)
            if len(matches)!=1:raise ValueError('E13 path cell absent from bound netlist')
            ports={k:' '.join(v.split()) for k,v in re.findall(r'\.(\w+)\s*\(\s*([^()]+?)\s*\)',matches[0])}
            if ports!=cell['ports']:raise ValueError('E13 path ports differ from bound netlist')
        result['input_files'].append(file_ref(examples_path))
        core=a['buckets']['core_excluding_constants']['area']-b['buckets']['core_excluding_constants']['area']
        constants=a['buckets']['constants']['area']-b['buckets']['constants']['area']
        result['paragraphs'].append(
            f'E13 combines T1 reassociation, Boolean factoring and decoded reading at MME. '
            f'Its screening area is {b["area"]:.5f}, saving {core:.5f} in core logic and '
            f'{constants:.5f} in constants against B02. Wrapper connections and 1,806 DFFs remain unchanged. '
            'The limiting W[1][8]-to-a[31] path enters a sum-only FA using W[1][19], W[1][4] '
            'and an inverted W[1][8], then connects through XOR/XNOR expansion logic; slack is '
            f'{float(b["path_summary"]["slack_ps"]):.1f} ps. This bounded trace neither reconstructs '
            'the full adder nor causally attributes the area reduction. Independent confirmation remains separate.')
        result['covered_run_ids'].extend([B02,E13])

    recipe_notes=[]
    if {E13,E17}.issubset(accepted):
        data=load_bound('docs/mechanism_data/E13_E17/observations.json',{'baseline':E13,'candidate':E17})
        a,b=data['runs']['baseline'],data['runs']['candidate']
        if (accepted[E13]['sources_sha256']!=accepted[E17]['sources_sha256']
                or (a['recipe_id'],b['recipe_id'])!=('MME','MMM')
                or a['buckets']['wrapper']!=b['buckets']['wrapper']
                or a['buckets']['constants']!=b['buckets']['constants']):
            raise ValueError('Same-RTL MMM/MME source or bucket correspondence differs')
        recipe_notes.append(f'On the same E13 sources, MMM adds {b["area"]-a["area"]:.5f} '
                            'core area relative to MME, with unchanged wrapper and constants area.')
        result['covered_run_ids'].extend([E13,E17])
    if {B02,E18}.issubset(accepted):
        data=load_bound('docs/mechanism_data/B02_E18/observations.json',{'baseline':B02,'candidate':E18})
        b=data['runs']['candidate']
        if (b['recipe_id']!='HHE' or b['variant_id']!='combo_t1_w0_b1_d1'
                or b['dff_count']!=1806 or b['buckets']['wrapper']['cells']!=b['leaf_count']
                or re.search(r'^module\s+sha256_core\b',(root/next(s['path'] for s in b['sources'] if s['kind']=='final_netlist')).read_text(),re.M)):
            raise ValueError('HHE flattened-top or register observation differs')
        recipe_notes.append(f'HHE maps that candidate to {b["area"]:.5f} area and {b["leaf_count"]} '
                            'leaves, retaining 1,806 DFFs but flattening the hierarchy. Its top-module '
                            'area bucket cannot be interpreted as the external wrapper alone.')
        result['covered_run_ids'].extend([B02,E18])
    if recipe_notes:
        result['paragraphs'].append(' '.join(recipe_notes)+' These adaptive recipe observations '
                                    'show that greater effort does not guarantee smaller area; they establish no statistical advantage.')

    failed=next((r for r in rows if r.get('run_id')==E05 and r.get('epoch_id')==epoch
                 and truth(r.get('eligible_current_epoch')) and not truth(r.get('historical'))
                 and truth(r.get('accepted_receipt')) and truth(r.get('terminal'))
                 and r.get('precheck_status')=='fail' and r.get('execution_status')=='tool_error'),None)
    if failed is not None:
        # Read this later diagnostic only when the requested snapshot itself
        # contains its settled failed attempt, never merely because it exists.
        path=root/'validation/rotate16_native_precheck_failure_20261028.refs.json'
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        source=data['raw_artifact_base']+'/precheck.stdout.log'
        ref=refs.get(source)
        expected=data['original_bound_identities']
        if (data['run_id']!=E05 or failed['variant_id']!='rotate16'
                or failed['sources_sha256']!=expected['candidate_sources_sha256']
                or not ref or ref.get('binding_verified') is not True
                or ref['sha256']!=expected['precheck_stdout_sha256']
                or hashlib.sha256((root/source).read_bytes()).hexdigest()!=ref['sha256']):
            raise ValueError('Snapshot does not bind the structural proof failure')
        log=(root/source).read_text()
        groups={}
        for name in re.findall(r'Compared points are: Non-equivalent \(reachable\)\s*'
                               r'\(G\)\s+\+\s+\d+\s+DFF\s+([^\s]+)',log):
            prefix=name.split('[')[0];groups[prefix]=groups.get(prefix,0)+1
        if (groups!=data['observed_non_equivalent_dff_groups'] or sum(groups.values())!=576
                or not re.search(r'^Equivalent\s+33\s+1235\s+1268\s*$',log,re.M)
                or not re.search(r'Number of NON-EQ compare points:\s+576\b',log)
                or not re.search(r'Number of Aborted compare points:\s+0\b',log)
                or not re.search(r'Number of Uncompared compare points\s*:\s+0\b',log)
                or 'FAIL:NONEQ' not in log or 'SHA_LEC_PROOF_COMPLETE' not in log
                or float(failed['genus_wall_s'])!=0 or not truth(failed.get('cost_final'))
                or not math.isclose(float(failed['complete_wall_s']),data['complete_wall_s'],abs_tol=1e-6)):
            raise ValueError('Structural proof failure evidence differs from the saved interpretation')
        result['paragraphs'].append(
            'The rotate16 candidate failed the frozen RTL precheck: Conformal reported 576 '
            'non-equivalent internal state bits (512 W-memory, 32 a, and 32 e). Although all '
            '33 primary outputs compared equivalent, these conditional results do not establish '
            'full-top sequential equivalence while internal obligations fail. This evidence does '
            'not establish an external behavioral counterexample. Synthesis was not run; the '
            f'failed attempt retained its {float(failed["complete_wall_s"]):.3f}-second cost.')
        result['input_files'].append(file_ref(path));result['native_sources'].append(ref)
        result['covered_run_ids'].append(E05)
    result['covered_run_ids']=sorted(set(result['covered_run_ids']))
    result['native_sources']=list({r['path']:r for r in result['native_sources']}.values())
    result['markdown']='\n\n'.join(result['paragraphs'])
    return result
