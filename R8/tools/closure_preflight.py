"""v3 controller-side read-only resource admission observation; no EDA."""
from pathlib import Path
import argparse, json, sys, time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from genus_random.remote import SSHTransport
from genus_random.native_admission import AdmissionDenied, bind_request
from genus_random.ledger import atomic_json


def run(context_path, output):
    context = json.loads(Path(context_path).read_text(encoding='utf-8'))
    now = time.time()
    request = {'operation_id': context['operation_id'], 'argv': [], 'input_text_files': {},
        'environment': {'TMPDIR': context['tmp_root']}, 'timeout_seconds': 120,
        'deadline_utc': min(now+120,context['owner_deadline_utc'])}
    request = bind_request(request,context,context.get('operation_class','bounded_deployment'))
    try:
        receipt = SSHTransport(admission_context=context).admit(request)
        code = 0
    except AdmissionDenied as error:
        receipt = dict(error.receipt, reason=str(error));code=2
    receipt.update(remote_writes=0,native_EDA_launches=0,controller_observed_utc=time.time(),canonical_root=context['canonical_root'])
    atomic_json(Path(output),receipt)
    return code


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--context',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    raise SystemExit(run(args.context,args.out))
