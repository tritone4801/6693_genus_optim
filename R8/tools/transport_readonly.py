"""Bounded explicit read-only status/fetch; never writes historical controller files."""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport

def main(argv):
    mode,context_file,operation,output=argv
    context=json.loads(Path(context_file).read_bytes());destination=Path(output).resolve()
    if destination.exists():raise ValueError('Use a new controller output directory')
    if not destination.is_relative_to(ROOT):raise ValueError('Controller output must remain under current R3')
    transport=SSHTransport(context)
    if mode=='status':
        receipt=transport.inspect(operation);destination.mkdir(parents=True,exist_ok=False)
        (destination/'status.json').write_text(json.dumps(receipt,sort_keys=True)+'\n')
    elif mode=='fetch':transport.fetch(operation,destination)
    else:raise ValueError('Read-only mode required')
if __name__=='__main__':main(sys.argv[1:])
