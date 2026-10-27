"""Explicit current v3 CLI; legacy scientific execution has no default route."""
from pathlib import Path
import argparse
import json
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description='SHA256/ASAP7 v3 bounded execution and offline portable consumers')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[2])
    commands = parser.add_subparsers(dest='command', required=True)
    audit = commands.add_parser('audit-export', help='Independent offline payload/delivery/readiness consumer; no SSH or EDA')
    audit.add_argument('--bundle', type=Path, required=True)
    audit.add_argument('--input-format', choices=['auto', 'payload', 'transport', 'exchange'], default='auto')
    audit.add_argument('--scope', choices=['payload', 'delivery', 'readiness'], default='delivery')
    audit.add_argument('--offline', action='store_true', required=True)
    for key in ('technology-root', 'parent-bundle', 'transport-commit', 'promotion-observation', 'required-claims', 'owner-envelope'):
        audit.add_argument('--' + key, type=Path)
    audit.add_argument('--owner-phase')
    audit.add_argument('--out', type=Path, required=True)
    reproduction = commands.add_parser('reproduce-fixed', help='Actual bounded current fixed worker; requires active v3 owner')
    for key in ('selection', 'environment', 'owner-budget', 'run-root'):
        reproduction.add_argument('--' + key, type=Path, required=True)
    reproduction.add_argument('--owner-phase', required=True)
    reproduction.add_argument('--budget-s', type=float, required=True)
    reproduction.add_argument('--plan-only', action='store_true')
    publish = commands.add_parser('publish-v3', help='One active publication owner: full audit, transport, commit, exchange, promotion')
    for key in ('repair', 'parent-bundle', 'technology-root', 'output-dir', 'current-pointer', 'status-paths'):
        publish.add_argument('--' + key, type=Path, required=True)
    for key in ('science-context', 'readiness-claims', 'parent-commit', 'parent-promotion'):
        publish.add_argument('--' + key, type=Path)
    publish.add_argument('--child-spec',type=Path,help='Frozen data for the actual same-process conditional handoff; never a serialized capability')
    for name in ('validate-fixed', 'validate-random'):
        sub = commands.add_parser(name, help='Pure raw science re-evaluation; never launches native work')
        sub.add_argument('--context', type=Path, required=True)
        sub.add_argument('--plan', type=Path, required=True)
        sub.add_argument('--receipts', type=Path, required=True)
    commands.add_parser('inspect', help='Read current protocol and owner status')
    for name in ('qualify', 'freeze', 'run-all', 'search', 'finalize', 'reproduce', 'clock-ladder'):
        sub = commands.add_parser(name, help='Disabled legacy execution; returns an explicit refusal')
        sub.add_argument('legacy_arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args(argv); root = args.root.resolve()
    if args.command == 'audit-export':
        from .closure_export import audit_export
        result = audit_export(bundle=args.bundle, technology_root=args.technology_root, scope=args.scope, offline=args.offline,
                              out=args.out, parent_bundle=args.parent_bundle, transport_commit=args.transport_commit,
                              promotion_observation=args.promotion_observation, input_format=args.input_format,
                              required_claims=args.required_claims, owner_envelope=args.owner_envelope, owner_phase=args.owner_phase)
    elif args.command == 'reproduce-fixed':
        from .reproduce_fixed import reproduce_fixed
        result = reproduce_fixed(selection=args.selection, environment=args.environment, owner_budget=args.owner_budget,
                                 owner_phase=args.owner_phase, budget_s=args.budget_s, run_root=args.run_root, plan_only=args.plan_only)
    elif args.command == 'publish-v3':
        from .advance_publication import publish_advance
        from .advance_export import load
        from .advance_handoff import publish_and_continue
        kwargs=dict(root=root,repair_root=args.repair,parent_bundle=args.parent_bundle,technology_root=args.technology_root,
                    output_dir=args.output_dir,current_pointer=args.current_pointer,status_paths=load(args.status_paths),
                    science_context=args.science_context,readiness_claims=args.readiness_claims,
                    parent_commit=args.parent_commit,parent_promotion=args.parent_promotion)
        result=publish_and_continue(kwargs,load(args.child_spec) if args.child_spec else None,authorized=True)
    elif args.command in {'validate-fixed', 'validate-random'}:
        from .advance_export import load
        from .science_validation import validate_fixed_evidence, validate_random_history
        context = load(args.context); records = load(args.receipts)
        result = (validate_fixed_evidence(root, context, load(args.plan), records) if args.command == 'validate-fixed'
                  else validate_random_history(root, context, load(args.plan), records))
    elif args.command == 'inspect':
        from .closure_budget import ClosureBudget
        candidates = [p for p in (root / 'repair').glob('*/envelope.json') if json.loads(p.read_text(encoding='utf-8')).get('schema') == 'sha256_execution_budget_v3']
        result = {'status': 'observed', 'root': str(root), 'current_owners': [
            {'envelope': str(p), 'protocol_id': ClosureBudget(p.parent).envelope['protocol_id'], 'phases': ClosureBudget(p.parent).phases()} for p in candidates],
            'legacy_execution_enabled': False}
    else:
        raise ValueError('Legacy ' + args.command + ' execution is disabled in v3; no old clock ladder, campaign or closed phase is restarted')
    from .advance_export import public
    print(json.dumps(public(result), sort_keys=True, ensure_ascii=False, allow_nan=False))
    return result.get('exit_code', 0)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        print(json.dumps({'status': 'incomplete', 'error_type': type(error).__name__, 'reason': str(error)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)
