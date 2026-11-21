"""Accept uniform typed CTS branch maps without weakening setting equality."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
from R9.physical.admission import split_tcl_list
from R9.physical.settings_readback import canonical_setting as scalar_setting,expected_settings


BRANCH_SETTINGS={'cts_target_max_transition_time','cts_target_skew','cts_target_max_capacitance','cts_max_fanout'}


def canonical_setting(attribute,value):
    base=scalar_setting(attribute,value)
    if attribute not in BRANCH_SETTINGS or base[0]!='list':
        return base
    words=split_tcl_list(value)
    if len(words)!=6 or sorted(words[::2])!=['leaf','top','trunk']:
        raise ValueError('Incomplete or duplicate CTS branch readback: '+attribute)
    values=[scalar_setting(attribute,v) for v in words[1::2]]
    if any(v[0]!='number' for v in values) or any(v!=values[0] for v in values[1:]):
        raise ValueError('CTS branch readbacks are not uniformly equal: '+attribute)
    return values[0]


def check_settings(log,frozen_run_tcl,plan,*,prefix='av',final_extraction=False):
    extra = []
    if final_extraction:
        script = Path(frozen_run_tcl)
        source = script.read_text()
        if (source.splitlines().count('source [file join $av_bundle winner_observe.tcl]') != 1
                or len(re.findall(r'(?m)^\s*av_extract_final\s*$', source)) != 1):
            raise ValueError('Final flow must source and invoke the bound extraction procedure once')
        overlay = (script.parent / 'winner_observe.tcl').read_text()
        bodies = re.findall(r'(?ms)^proc av_extract_final \{\} \{\r?\n(.*?)^\}\s*$', overlay)
        if len(bodies) != 1:
            raise ValueError('Ambiguous or missing final extraction procedure')
        extra = bodies
    expected=Counter((a,canonical_setting(a,v)) for a,v in expected_settings(
        frozen_run_tcl,plan,prefix=prefix,extra_executed_tcl=extra))
    requested=[];observations=[]
    for line in log.splitlines():
        if not line.startswith(prefix.upper()+'_SETTING '):
            continue
        words=split_tcl_list(line)
        if len(words)!=6 or words[2]!='requested' or words[4]!='actual':
            raise ValueError('Malformed setting readback')
        attribute,wanted,actual=words[1],words[3],words[5]
        target,observed=canonical_setting(attribute,wanted),canonical_setting(attribute,actual)
        if target[0]=='boolean' and observed[0]=='number' and observed[1] in (0,1):
            observed=('boolean',bool(observed[1]))
        if target[0]==observed[0]=='number':
            equal=abs(target[1]-observed[1])<=Decimal('1e-9')*max(Decimal(1),abs(target[1]))
        else:
            equal=target==observed
        if not equal:
            raise ValueError('Actual setting differs from requested: '+attribute)
        requested.append((attribute,target))
        observations.append({'attribute':attribute,'requested':wanted,'actual':actual})
    if Counter(requested)!=expected:
        actual = Counter(requested)
        raise ValueError(f'Missing, duplicate, foreign or changed frozen setting request: '
                         f'missing={list((expected-actual).elements())}, extra={list((actual-expected).elements())}')
    return {'complete':True,'count':len(observations),'observations':observations}
