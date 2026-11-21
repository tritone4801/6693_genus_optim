"""Replay requested/actual settings against frozen Tcl without evaluating Tcl."""
from collections import Counter
from decimal import Decimal
from pathlib import Path
import re
try:
    from .admission import split_tcl_list
except ImportError:
    from admission import split_tcl_list

def canonical_setting(attribute,value):
    if value in ('true','false','yes','no','on','off'):
        return ('boolean',value in ('true','yes','on'))
    match=re.fullmatch(r'([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)([A-Za-z]*)',value)
    if match:
        scales={'':Decimal(1)}
        if attribute in ('cts_target_max_transition_time','cts_target_skew'):
            scales.update(ps=Decimal(1),ns=Decimal(1000),fs=Decimal('.001'))
        if attribute=='cts_target_max_capacitance':scales.update(ff=Decimal(1),pf=Decimal(1000),f=Decimal('1e15'))
        unit=match[2].lower()
        if unit not in scales:raise ValueError('Unknown native setting unit: '+attribute)
        return ('number',Decimal(match[1])*scales[unit])
    return ('list',tuple(split_tcl_list(value)))

def expected_settings(frozen_run_tcl,plan,*,prefix='r9',extra_executed_tcl=()):
    path=Path(frozen_run_tcl);source=path.read_text();texts=[source]
    if plan['power_grid_mode']=='original_rules_ring_stripe_core_pin_v1':texts.append((path.parent/'power_grid.tcl').read_text())
    texts.extend(extra_executed_tcl)
    rows=[]
    for text in texts:
        for match in re.finditer(r'(?m)^\s*'+re.escape(prefix)+r'_set\s+(\w+)\s+([^\r\n]+)\s*$',text):
            attr,value=match[1],match[2].strip()
            dynamic=re.fullmatch(r'\$'+re.escape(prefix)+r'\((cts_buffers|cts_inverters)\)',value)
            if dynamic:value=' '.join(plan['settings'][dynamic[1]])
            elif '$' in value or '[' in value or ';' in value:raise ValueError('Unsupported dynamic setting source: '+attr)
            rows.append((attr,value))
        for match in re.finditer(r'foreach\s+\{attribute value\}\s+\{(.*?)\}\s+\{'+re.escape(prefix)+r'_set \$attribute \$value\}',text,re.S):
            words=split_tcl_list(match[1])
            if len(words)%2:raise ValueError('Odd frozen attribute/value list')
            rows.extend(zip(words[::2],words[1::2]))
        for match in re.finditer(r'foreach attribute\s+\{([^}]+)\}\s+\{'+re.escape(prefix)+r'_set \$attribute ([^}]+)\}',text):
            rows.extend((attr,match[2].strip()) for attr in split_tcl_list(match[1]))
    if not rows:raise ValueError('No frozen settings parsed')
    return rows

def check_settings(log,frozen_run_tcl,plan,*,prefix='r9'):
    expected=Counter((a,canonical_setting(a,v)) for a,v in expected_settings(frozen_run_tcl,plan,prefix=prefix))
    requested=[];observations=[]
    for line in log.splitlines():
        if not line.startswith(prefix.upper()+'_SETTING '):continue
        words=split_tcl_list(line)
        if len(words)!=6 or words[2]!='requested' or words[4]!='actual':raise ValueError('Malformed setting readback')
        attribute,wanted,actual=words[1],words[3],words[5]
        target=canonical_setting(attribute,wanted)
        observed=canonical_setting(attribute,actual)
        if target[0]=='boolean' and observed[0]=='number' and observed[1] in (0,1):observed=('boolean',bool(observed[1]))
        if target[0]==observed[0]=='number':
            equal=abs(target[1]-observed[1])<=Decimal('1e-9')*max(Decimal(1),abs(target[1]))
        else:equal=target==observed
        if not equal:raise ValueError('Actual setting differs from requested: '+attribute)
        requested.append((attribute,target));observations.append({'attribute':attribute,'requested':wanted,'actual':actual})
    if Counter(requested)!=expected:raise ValueError('Missing, duplicate, foreign or changed frozen setting request')
    return {'complete':True,'count':len(observations),'observations':observations}
