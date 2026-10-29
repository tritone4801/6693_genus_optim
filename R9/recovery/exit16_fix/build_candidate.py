"""Build review-only copies and a patch. Never edits the frozen producer."""
from pathlib import Path
import difflib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Frozen source anchor differs: '+old[:80])
    return text.replace(old, new, 1)


def parser(text):
    text = replace_once(text, "        if failed:\n            diagnostic=", "        expected_noneq=(binding['role']=='negative_control' and execution.get('exit_code')==16)\n        if failed and not expected_noneq:\n            diagnostic=")
    text = replace_once(text, "        if execution.get('execution_status')!='completed' or execution.get('exit_code')!=0:\n            raise ValueError('Native proof did not complete normally')", """        if expected_noneq:
            if execution.get('execution_status')!='tool_error' or execution.get('terminal') is not True:
                raise ValueError('Expected NON-EQ requires an actually terminal exit-16 process')
            if execution.get('remaining_stage_owned')!=[] or execution.get('remaining_owned')!=[]:
                raise ValueError('Expected NON-EQ still owns descendants')
            if execution.get('committed_before_deadline') is not True:
                raise ValueError('Expected NON-EQ receipt is not committed before deadline')
            a,b,d=(execution.get(k) for k in ('started_at','ended_at','deadline'))
            if not all(type(v) in (int,float) for v in (a,b,d)) or not (a<=b<=d):
                raise ValueError('Expected NON-EQ execution interval is invalid or late')
            if text.rstrip().splitlines()[-1] != '// Command: exit -f':
                raise ValueError('Expected NON-EQ lacks the final normal exit command')
        elif execution.get('execution_status')!='completed' or execution.get('exit_code')!=0:
            raise ValueError('Native proof did not complete normally')""")
    text = replace_once(text, "        if any(not row['status'].lower().startswith('equivalent') for row in points+merges):raise ValueError('Aborted/notcompared/nonstandard native compare point')", """        if expected_noneq:
            failed=[row for row in points if row['status']=='Non-equivalent (reachable)']
            if len(failed)!=1 or any(failed[0][side][3:] != ('PO','/error') for side in ('golden','revised')):
                raise ValueError('Expected negative fixture must fail exactly the declared public /error output')
            if any(row not in failed and row['status']!='Equivalent (reachable)' for row in points+merges):
                raise ValueError('Negative fixture contains aborted/uncompared/nonstandard compare points')
        elif any(not row['status'].lower().startswith('equivalent') for row in points+merges):
            raise ValueError('Aborted/notcompared/nonstandard native compare point')""")
    text = replace_once(text, "        if not re.search(r'(?im)Compare\\s+Results?\\s*[:=]\\s*PASS\\b',sections['verification']):raise ValueError('Native full verification result is not PASS')", """        required_result='FAIL:NONEQ' if expected_noneq else 'PASS'
        if not re.search(r'(?im)Compare\\s+Results?\\s*[:=]\\s*'+re.escape(required_result)+r'\\s*$',sections['verification']):
            raise ValueError('Native complete verification verdict is inconsistent')""")
    text = replace_once(text, "        if verdict_counts!={'EQ':str(len(points)+len(merges)),'NON-EQ':'0','Aborted':'0','Uncompared':'0'}:", "        if verdict_counts!={'EQ':str(len(points)+len(merges)-(1 if expected_noneq else 0)),\n                            'NON-EQ':'1' if expected_noneq else '0','Aborted':'0','Uncompared':'0'}:")
    text = replace_once(text, "        if binding['role']=='negative_control':raise ValueError('Observable negative control unexpectedly proved equivalent')", """        if expected_noneq:
            if len(expected)!=33 or len(states)==0:
                raise ValueError('Expected negative lacks full SHA wrapper/state coverage')
            if re.search(r'(?im)^.*(?:\\bfatal\\b|\\binternal error\\b|\\blicense (?:error|failure)\\b).*$',text):
                raise ValueError('Native fatal/internal/license diagnostic remains')
            result.update(status='mismatch',preservation_status='mismatch',evidence_status='valid',qualified=False,
                expected_negative_control=True,credible_counterexample=False,failed_points=failed,
                normal_completion=True,native_exit_code=16,
                completion_basis='declared_error_output_noneq_only_exit16_full_reports_v1',
                compare_points=len(points)+len(merges),cross_compare_points=len(points),merge_points=len(merges),
                state_points=len(states),public_output_bits=len(expected),
                native_counts={'compared':len(points)+len(merges),'failed':1,'aborted':0,'unmapped':0,'blackboxes':0},
                parser_implementation=bound(__file__))
            return result
        if binding['role']=='negative_control':raise ValueError('Observable negative control unexpectedly proved equivalent')""")
    return text


def worker(text):
    return replace_once(text, """    return bool(expected and verdict.get('normal_completion') is True and len(stages)==1
                and stages[0]['name']=='precheck' and stages[0].get('terminal') is True
                and stages[0].get('execution_status')=='completed' and stages[0].get('exit_code')==0)""", """    if not (expected and verdict.get('normal_completion') is True and len(stages)==1
            and stages[0]['name']=='precheck' and stages[0].get('terminal') is True):
        return False
    stage=stages[0]
    if role=='negative_control':
        return bool(verdict.get('completion_basis')=='declared_error_output_noneq_only_exit16_full_reports_v1'
            and verdict.get('native_exit_code')==16 and verdict.get('public_output_bits')==33
            and stage.get('execution_status')=='tool_error' and stage.get('exit_code')==16)
    return stage.get('execution_status')=='completed' and stage.get('exit_code')==0""")


def adapter(text):
    return replace_once(text, "            'normal_completion':proof.get('normal_completion') is True}", """            'normal_completion':proof.get('normal_completion') is True}
        if is_fixture and proof.get('expected_negative_control') is True:
            normalized_proof.update(expected_negative_control=True,
                native_exit_code=proof.get('native_exit_code'),completion_basis=proof.get('completion_basis'))""")


def completion(text):
    return replace_once(text, """    if native["phase"] == "qualification":
        require("precheck" in named and named["precheck"].get("exit_code") == 0
                and named["precheck"].get("execution_status") == "completed",
                "qualification fixture lacks completed native proof subprocess")""", """    if native["phase"] == "qualification":
        stage=named.get("precheck", {})
        proof=receipt.get("proof", {})
        ordinary=(stage.get("exit_code")==0 and stage.get("execution_status")=="completed")
        expected_negative=(native.get("fixture_id")=="negative_control"
            and proof.get("status")=="fail" and proof.get("normal_completion") is True
            and proof.get("expected_negative_control") is True and proof.get("native_exit_code")==16
            and proof.get("completion_basis")=="declared_error_output_noneq_only_exit16_full_reports_v1"
            and stage.get("exit_code")==16 and stage.get("execution_status")=="tool_error")
        require(ordinary or expected_negative, "qualification fixture lacks completed native proof subprocess")""")


def main():
    patches=[]
    for name, transform in [('native/scientific/preservation_merge.py',parser),('native/worker.py',worker),
                            ('native/adapter.py',adapter),('protocol/completion.py',completion)]:
        original=(ROOT/name).read_text(encoding='utf-8')
        changed=transform(original)
        compile(changed,name,'exec')
        target=HERE/'candidate'/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(changed,encoding='utf-8')
        patches.extend(difflib.unified_diff(original.splitlines(True),changed.splitlines(True),
            fromfile='a/'+name,tofile='b/'+name))
    (HERE/'exit16_expected_negative.patch').write_text(''.join(patches),encoding='utf-8')
    print('Wrote isolated candidate copies and review patch; no live producer changed')


if __name__=='__main__':main()
