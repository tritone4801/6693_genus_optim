"""Concise H4 reporting from one bound immutable snapshot; no native work.

The saved physical comparison gate is the authority. This module never turns
missing, pending, failed, synthetic or foreign-contract evidence into success.
"""
from __future__ import annotations
import hashlib
import json
import math
from pathlib import Path
import re

LIMITS=('The physical scope is LVT/TT with no independent numerical RC calibration or production sign-off. '
        'This scope does not establish a cross-seed statistical distribution; '
        'fixed core/die geometry supports no die-shrink claim.')
ROLES={'baseline_pilot':'Baseline pilot','confirmed_winner':'Winner','baseline_repeat':'Baseline repeat'}


def _number(value, *, positive=False):
    if isinstance(value,bool) or value is None:return None
    try:value=float(value)
    except (ValueError,TypeError):return None
    return value if math.isfinite(value) and (not positive or value>0) else None


def _fmt(value, digits=3, *, positive=False):
    value=_number(value,positive=positive)
    return 'unknown' if value is None else f'{value:.{digits}f}'


def _table(headers,rows):
    def line(row):return '| '+' | '.join(str(x).replace('|','/').replace('\n',' ') for x in row)+' |'
    return '\n'.join([line(headers),line(['---']*len(headers))]+[line(r) for r in rows])


def _same_ref(a,b):
    return (isinstance(a,dict) and isinstance(b,dict) and
            re.fullmatch(r'[0-9a-f]{64}',str(a.get('sha256',''))) is not None and
            type(a.get('bytes')) is int and a['bytes']>=0 and
            a['sha256']==b.get('sha256') and a['bytes']==b.get('bytes'))


def _paired(rows,sources):
    """Every plotted synthesis value belongs to this exact physical input."""
    pairs=[]
    for row in rows:
        if row.get('qualified') is not True:continue
        source=sources.get(row.get('run_id')) or {}
        main=row.get('main') or {}
        if (source.get('run_id')!=main.get('run_id') or source.get('candidate')!=main.get('candidate')
            or not _same_ref(source.get('source_ref'),main.get('receipt'))):continue
        synthesis=_number((source.get('measurement') or {}).get('area_library_area'),positive=True)
        routed=_number((row.get('measurement') or {}).get('area_library_area'),positive=True)
        if synthesis is None or routed is None:continue
        pairs.append({'run_id':row['run_id'],'role':row['role'],'synthesis_run_id':source['run_id'],
            'synthesis_area_library_area':synthesis,'routed_area_library_area':routed,
            'synthesis_source_ref':source['source_ref']})
    return pairs


def _plot(pairs,output,qualified):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    directory=Path(output)/'figures';directory.mkdir(parents=True,exist_ok=True)
    png=directory/'figure_4_physical_retention.png';svg=png.with_suffix('.svg')
    if png.exists() or svg.exists():raise FileExistsError('Refuse to overwrite an existing physical figure')
    with plt.rc_context({'font.size':8,'axes.labelsize':8,'axes.titlesize':8.5,'legend.fontsize':7}):
        fig,ax=plt.subplots(figsize=(3.35,2.8))
        for pair in pairs:
            winner=pair['role']=='confirmed_winner';repeat=pair['role']=='baseline_repeat'
            ax.plot([0,1],[pair['synthesis_area_library_area'],pair['routed_area_library_area']],
                marker='s' if winner else 'o',markersize=4,color='#c2410c' if winner else '#1d4ed8',
                linestyle='--' if repeat else '-',linewidth=1.3,label=ROLES.get(pair['role'],pair['role']))
        ax.set_xticks([0,1],['Exact synthesis input','Postroute'])
        ax.set_ylabel('Cell area (library_area)')
        ax.set_title('Figure 4. Matched synthesis / physical inputs')
        ax.grid(axis='y',alpha=.22);ax.set_xlim(-.12,1.12)
        ax.spines[['top','right']].set_visible(False)
        ax.legend(loc='best',frameon=False)
        fig.tight_layout();fig.savefig(png,dpi=300);fig.savefig(svg);plt.close(fig)
    identities='; '.join(f'{p["run_id"]} ← {p["synthesis_run_id"]}' for p in pairs)
    caption=('**Figure 4. Exact-input physical comparison.** Each line joins one physical attempt to its own '
        'bound synthesis input receipt ('+identities+'). These input areas are not substituted campaign '
        'min-baseline/max-winner statistics. '+('The saved physical comparison gate qualified.' if qualified else
        'The comparison remains provisional; this plot does not qualify retention.'))
    return {'number':4,'png':str(png.resolve()),'svg':str(svg.resolve()),'caption':caption,
        'paired_run_ids':[p['run_id'] for p in pairs],'pairs':pairs,
        'source_refs':[p['synthesis_source_ref'] for p in pairs]}


def _empty(status,text,diagnostics=None):
    return {'markdown':text+'\n\n'+LIMITS,'figures':[],'status':status,
            'comparison_qualified':False,'diagnostics':diagnostics or []}


def build_physical_report(snapshot_dir,output_dir,*,main_contract_sha256,plot=True):
    """Return markdown, figure metadata, status and the saved qualified state.

    Figures are written only for actual qualified baseline/winner pairs. No
    physical projection means explicit unrun text and no output files/import of
    a plotting library. Source association failures remain visible and unqualified.
    """
    if not re.fullmatch(r'[0-9a-f]{64}',str(main_contract_sha256)):
        raise ValueError('Exact main contract SHA256 required for H4 reporting')
    snapshot=Path(snapshot_dir).resolve()
    index=json.loads((snapshot/'evidence_index.json').read_text(encoding='utf-8-sig'))
    ref=index.get('physical_results')
    if not ref:return _empty('unrun','H4 is **unrun** in this snapshot: no bound physical result projection is available. No routed-area or retention result is claimed.')
    target=(snapshot/ref['path']).resolve()
    if not target.is_relative_to(snapshot):raise ValueError('Physical snapshot reference escapes its immutable snapshot')
    raw=target.read_bytes()
    if len(raw)!=ref.get('bytes') or hashlib.sha256(raw).hexdigest()!=ref.get('sha256'):
        raise ValueError('Physical snapshot bytes differ from evidence_index binding')
    value=json.loads(raw)
    if value.get('schema')!='r9_1_physical_analysis_snapshot_v1':raise ValueError('Unknown physical snapshot schema')
    projection=value.get('projection') or {};contract=value.get('physical_contract') or {}
    diagnostics=list(value.get('diagnostics') or [])
    if (projection.get('schema')!='r9_physical_result_projection_v1' or value.get('source_bindings_valid') is not True
        or contract.get('schema')!='r9_physical_contract_v1' or contract.get('synthetic') is not False
        or projection.get('synthetic') is True or projection.get('uses_synthesis_area_as_postroute') is not False
        or projection.get('signoff_claim') is not False):
        return _empty('unbound','H4 remains **unresolved**: the saved physical source/gate association is invalid. '
            +' '.join(str(x) for x in diagnostics[:2]),diagnostics)
    if (contract.get('main_contract') or {}).get('sha256')!=main_contract_sha256:
        return _empty('main_contract_mismatch','H4 is **unresolved for this main contract**: the physical contract binds a different synthesis campaign. No cross-contract retention comparison is made.')
    rows=projection.get('attempts') or []
    if not isinstance(rows,list) or len({r.get('run_id') for r in rows})!=len(rows):
        raise ValueError('Physical snapshot has malformed or duplicate attempt identities')
    if any(r.get('synthetic') is True or r.get('synthetic_test_only') is True for r in rows):
        return _empty('unbound','H4 is unresolved: synthetic attempts cannot enter a native results report.')
    if any((r.get('main') or {}).get('contract',{}).get('sha256') not in (None,main_contract_sha256) for r in rows):
        return _empty('main_contract_mismatch','H4 is unresolved: an attempt binds a different main contract.')
    status=str(projection.get('status') or 'unknown')
    if not rows:return _empty(status,'H4 has **no completed physical observations** in this snapshot; saved status is `'+status+'`. No result figure is generated.')
    rows=sorted(rows,key=lambda r:(list(ROLES).index(r['role']) if r.get('role') in ROLES else 99,str(r.get('run_id'))))
    disposition=value.get('final_disposition') or {}
    qualified=(value.get('comparison_qualified') is True and projection.get('cost_final') is True
        and disposition.get('postroute_comparison_qualified') is True
        and disposition.get('status')=='comparison_complete' and disposition.get('terminal') is True
        and disposition.get('unresolved_operations')==[] and
        [r.get('role') for r in rows]==list(ROLES) and all(r.get('qualified') is True for r in rows))
    area_rows=[];check_rows=[]
    for row in rows:
        measurement=row.get('measurement') or {};route=(measurement.get('stages') or {}).get('route') or {}
        area_rows.append([row['run_id']+' / '+ROLES.get(row.get('role'),str(row.get('role'))),
            *[_fmt(measurement.get(key),positive=True) for key in
              ('area_library_area','coordinate_cell_area','coordinate_core_area','coordinate_die_area')]])
        slack='/'.join(_fmt((route.get(k) or {}).get('worst_reported_slack_ps'),2) for k in ('setup','hold'))
        checks='/'.join(_fmt((route.get(k) or {}).get('violations'),0) for k in ('geometry_check','connectivity_check'))
        proof=row.get('final_proof') or {}
        proof_text=('pass / 33' if proof.get('qualified') is True and proof.get('normal_completion') is True and
                    proof.get('public_output_bits')==33 else str(proof.get('status') or 'unknown'))
        state=('qualified' if row.get('qualified') is True else 'unqualified')+'; '+str(row.get('execution_status') or 'unknown')
        check_rows.append([row['run_id'],slack,checks,proof_text,state])
    markdown='H4 saved status is `'+status+'`; '+('the saved physical comparison gate is qualified.' if qualified else
        'retention is not qualified by the saved comparison gate.')
    if any(row.get('qualified') is True for row in rows):
        markdown+='\n\n'+_table(['Attempt / role','Lib. area','Cell coord. area','Core area','Die area'],area_rows)
        markdown+='\n\n'+_table(['Attempt','Route setup/hold (ps)','DRC/connectivity','Final LEC','Status'],check_rows)
    else:
        markdown+=f' The {len(rows)} actual physical attempt(s) produced no qualified postroute measurement. Area, timing, DRC and connectivity values remain unknown.'
    markdown+='\n\nCoordinate areas use the bound 4× LEF coordinate space; they are separate from library_area. Unknown remains unknown.'
    for failure in value.get('native_failures',[]):
        matching=next((r for r in rows if r.get('run_id')==failure.get('run_id') and r.get('qualified') is not True),None)
        if (matching and failure.get('role')=='baseline_pilot' and failure.get('diagnostic_code')=='TCLCMD-981'
            and failure.get('command')=='write_sdc' and failure.get('stage')=='import'
            and failure.get('observed_stages')==['import'] and failure.get('native_exit_code')==1
            and failure.get('final_proof_started') is False and failure.get('qualification_changed') is False):
            markdown+=' The baseline pilot stopped during import: the installed Stylus interface rejected the positional SDC output argument to `write_sdc` (TCLCMD-981, exit 1). Placement, CTS, routing and final LEC were not reached. The frozen failure-stop rule closed the physical study after this attempt; H4 remains unassessed.'
    sources=value.get('synthesis_sources') or {};pairs=_paired(rows,sources)
    paired_roles={p['role'] for p in pairs};have_pair='confirmed_winner' in paired_roles and bool(paired_roles & {'baseline_pilot','baseline_repeat'})
    if qualified:
        baselines=[r for r in rows if r['role'].startswith('baseline')]
        winner=next(r for r in rows if r['role']=='confirmed_winner')
        b=[_number((r.get('measurement') or {}).get('area_library_area'),positive=True) for r in baselines]
        w=_number((winner.get('measurement') or {}).get('area_library_area'),positive=True)
        if len(b)==2 and all(v is not None for v in b) and w is not None:
            gain=100*(min(b)-w)/min(b)
            markdown+=f' The routed winner is {abs(gain):.2f}% '+('smaller' if gain>0 else 'larger' if gain<0 else 'different')+' than the minimum of the two qualified physical baseline observations.'
            if gain==0:markdown=markdown.rsplit(' The routed winner',1)[0]+' The routed winner equals the minimum qualified physical baseline area.'
        else:markdown+=' The qualified comparison has incomplete area fields in this reporting projection; no magnitude is derived.'
    if not have_pair:markdown+=' No qualified baseline/winner postroute pair is available, so Figure 4 is omitted.'
    figures=[]
    if plot and have_pair:
        figure=_plot(pairs,output_dir,qualified);figures.append(figure)
        markdown+='\n\n![Figure 4](figures/'+Path(figure['png']).name+')\n\n'+figure['caption']
    markdown+='\n\n'+LIMITS
    return {'markdown':markdown,'figures':figures,'status':status,'comparison_qualified':qualified,
        'diagnostics':diagnostics,'source_ref':ref,'paired_run_ids':[p['run_id'] for p in pairs]}
