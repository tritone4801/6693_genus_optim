"""Reproducible AUTO_VLSI entry surface; no implicit development audit."""
import argparse
import json
from pathlib import Path
from .common import ContractError, read_json


def main():
    parser = argparse.ArgumentParser(prog="python -m auto_vlsi")
    commands = parser.add_subparsers(dest="command", required=True)
    q = commands.add_parser("qualify")
    q.add_argument("--evidence", required=True)
    q.add_argument("--out", required=True)
    f = commands.add_parser("freeze")
    f.add_argument("--config", required=True)
    f.add_argument("--qualification", required=True)
    f.add_argument("--out", required=True)
    r = commands.add_parser("run")
    r.add_argument("--protocol", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--campaign-id", required=True)
    s = commands.add_parser("resume")
    s.add_argument("--campaign", required=True)
    p = commands.add_parser("report")
    p.add_argument("--campaign", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--no-plots", action="store_true")
    c = commands.add_parser("confirm")
    c.add_argument("--campaign", required=True)
    c.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.command == "qualify":
        from .entry import verify_qualification
        result = verify_qualification(args.evidence, args.out)
    elif args.command == "freeze":
        from .entry import freeze
        result = freeze(args.config, args.qualification, args.out)
    elif args.command == "report":
        from .report import report
        result = report(args.campaign, args.out, plots=not args.no_plots)
    elif args.command == "confirm":
        from .confirmation import confirm
        result = confirm(args.campaign, args.out)
    else:
        from .controller import Session
        from .report import seal
        session = Session(args.out, args.protocol, create=True, campaign_id=args.campaign_id) if args.command == "run" else Session(args.campaign)
        try:
            status = session.run_search()
            result = seal(session, status)
        finally:
            session.close()
    print(json.dumps({k: result.get(k) for k in ("campaign_id", "status", "campaign_status", "main_target", "exact_gain_percent")}, sort_keys=True))


if __name__ == "__main__":
    main()
