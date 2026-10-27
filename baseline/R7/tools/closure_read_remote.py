"""Bounded SSH read-only documentation/observation helper for active closure phases."""
from pathlib import Path
import argparse, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from genus_random.remote import SSHTransport
from genus_random.closure_budget import ClosureBudget

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--source',required=True);p.add_argument('--out',required=True)
    p.add_argument('--phase',required=True);p.add_argument('args',nargs='*');a=p.parse_args()
    budget=ClosureBudget(ROOT/'repair/closure_20261024_r1');budget.active(a.phase)
    out=ROOT/a.out
    if out.exists():raise ValueError('Read-only evidence output already exists; use a new observation ID')
    out.parent.mkdir(parents=True,exist_ok=True)
    raw=SSHTransport()._python((ROOT/a.source).read_text(),*a.args,timeout=min(30,budget.remaining(a.phase)))
    out.write_bytes(raw)
    print(raw.decode('utf-8','replace'))
