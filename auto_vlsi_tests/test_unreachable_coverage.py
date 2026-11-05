"""Native-format coverage fixtures: no EDA or qualification claims."""
import pytest
from auto_vlsi.common import ContractError
from auto_vlsi.proof import sequential_constant_coverage


PROFILE = {'flatten_model': {'sequential_constant': {'C1': False, 'C2': True},
                             'sequential_constant_x_to': 'NONE'}}


def captured_format():
    # Format observed in the bounded Conformal 21.20 native classification
    # probe. The production verifier does not whitelist any state pathname.
    summary = ('Golden:\nUnmapped points   DFF       Total\n'
               'Unreachable       1         1\n')
    details = ('1. Unmapped gate:\n'
               '  (G)   882    DFF  /core/controller_reg[2] (SEQCONST)\n'
               'Report reachability information for\n'
               '  (G)   882    DFF  /core/controller_reg[2]\n'
               '  SEQCONST: The gate is remodeled to a sequential constant\n'
               '1 unmapped points reported\n'
               '1 Golden unreachable points reported\n'
               '0 Revised unreachable points reported\n')
    sections = {'unmapped_golden': summary, 'unmapped_revised': summary,
                'notmapped_golden': '0 unmapped points reported\n',
                'notmapped_revised': '0 unmapped points reported\n',
                'unreachable_golden': details, 'unreachable_revised': '0 unmapped points reported\n'}
    return '\n'+''.join('SHA_LEC_REPORT_BEGIN '+k+'\n'+v+'SHA_LEC_REPORT_END '+k+'\n' for k,v in sections.items())


def test_only_native_classified_sequential_constant_is_discharged():
    states, check = sequential_constant_coverage(captured_format(), 'C2', PROFILE)
    assert states == {'golden': [{'native_id': '882', 'type': 'DFF',
                                'path': '/core/controller_reg[2]', 'class': 'SEQCONST'}], 'revised': []}
    assert check('Golden:\nUnmapped points   DFF       Total\nUnreachable       1         1\n', 'golden') == states['golden']
    with pytest.raises(ContractError, match='raw section'):
        check('changed summary', 'golden')


@pytest.mark.parametrize('old,new', [
    ('0 unmapped points reported', '1 unmapped points reported'),
    ('(SEQCONST)', '(UNLOADED)'),
    ('(SEQCONST)', '(PO_IGNORED)'),
    ('DFF  /core/controller_reg', 'CUT  /core/controller_reg'),
    ('Unreachable       1         1', 'Not-mapped        1         1'),
    ('Unreachable       1         1', 'Unreachable       2         2'),
    ('1 Golden unreachable points reported', '2 Golden unreachable points reported'),
    ('(G)   882', '(R)   882'),
])
def test_unresolved_or_unexplained_state_is_never_normalized_away(old, new):
    with pytest.raises(ContractError):
        sequential_constant_coverage(captured_format().replace(old,new), 'C2', PROFILE)


def test_c1_and_forced_unknown_state_cannot_use_the_discharge():
    with pytest.raises(ContractError, match='C2 normalization'):
        sequential_constant_coverage(captured_format(), 'C1', PROFILE)
    forced = {'flatten_model': dict(PROFILE['flatten_model'], sequential_constant_x_to='0')}
    with pytest.raises(ContractError, match='unknown state'):
        sequential_constant_coverage(captured_format(), 'C2', forced)
