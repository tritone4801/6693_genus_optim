#!/usr/bin/env python3
"""Exercise production rotate16 RTL plus sampled state relation and boundary control.

All RTL comes from the pinned production generator. The monitor is a test
assertion, not an assumption or a Conformal proof. Native eligibility remains
subject to independent complete-top formal proof.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import run_rtl_regression as regression

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-dir', type=Path, default=ROOT / 'golden')
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--iverilog-bin', default='iverilog')
    p.add_argument('--iverilog-base')
    p.add_argument('--vvp-bin', default='vvp')
    args = p.parse_args()
    if args.output_dir.exists():
        p.error('output directory exists; use a new path')
    out = args.output_dir.resolve()
    out.mkdir(parents=True)
    spec = json.loads((ROOT / 'config/candidates/rotate16.json').read_text())
    manifest = regression.gen.generate(args.source_dir, out / 'candidate', spec)
    regression.gen.verify_manifest(out / 'candidate', args.source_dir)
    original = regression.gen.load_golden(args.source_dir)
    candidate = {name: (out / 'candidate/sources' / name).read_text() for name in original}
    ordinary = regression.compile_and_run(args, out / 'standard_build', original, candidate)
    tb_path = ROOT / 'tests/tb_sha256_differential.v'
    monitor = ROOT / 'tests/rotate16_relation_monitor.vh'
    tb = tb_path.read_text()
    if tb.count('endmodule') != 1:
        raise ValueError('unexpected testbench structure')
    monitored_tb = out / 'tb_sha256_rotate16_monitored.v'
    monitored_tb.write_text(tb.replace('endmodule', monitor.read_text() + '\nendmodule'))
    monitored = regression.compile_and_run(args, out / 'relation_build', original, candidate, monitored_tb)
    wrong_boundary = dict(candidate)
    wrong_boundary['sha256_w_mem.v'] = regression.gen.replace_once(candidate['sha256_w_mem.v'],
        '(w_ctr_reg < 16) ? w_mem[0] : w_new', '(w_ctr_reg < 15) ? w_mem[0] : w_new')
    negative = regression.compile_and_run(args, out / 'boundary_negative_build', original, wrong_boundary, monitored_tb)
    detected = negative['status'] == 'simulation_failed' and 'STATE_REL_FAIL' in negative.get('simulation', {}).get('output', '')
    passed = ordinary['status'] == monitored['status'] == 'pass' and detected
    version_args = [args.iverilog_bin] + (['-B', args.iverilog_base] if args.iverilog_base else [])
    version = regression.command(version_args + ['-V'])
    report = {
        'schema': 'auto_vlsi_r9_1_rotate16_production_simulation_v1',
        'status': 'pass' if passed else 'failed', 'invocation': sys.argv,
        'simulator': 'Icarus Verilog', 'simulator_version': version['output'].splitlines()[:3],
        'golden_sources_sha256': regression.gen.SOURCE_HASHES,
        'candidate_id': manifest['candidate_id'], 'spec': manifest['spec'],
        'spec_sha256': manifest['spec_sha256'], 'generator_sha256': manifest['generator_sha256'],
        'identity_producer_sha256': manifest['identity_producer_sha256'],
        'candidate_sha256': {r['file']: r['sha256'] for r in manifest['candidate']['files']},
        'runner_sha256': digest(Path(__file__)), 'base_testbench_sha256': digest(tb_path),
        'base_regression_runner_sha256': digest(ROOT / 'tests/run_rtl_regression.py'),
        'relation_monitor_sha256': digest(monitor),
        'standard_regression': ordinary, 'relation_regression': monitored,
        'boundary_negative_control': negative, 'boundary_negative_detected': detected,
        'proof_scope': 'full_top_sequential', 'formal_status': 'not_run',
        'native_ppa_status': 'not_run', 'native_tools_launched': 0,
        'qualification': {'described': True, 'locally_checked': passed,
                          'native_proof_qualified': False, 'admitted': False},
        'semantics': 'finite binary simulation after reset; four-state equivalence not claimed',
        'claim_scope': 'finite full-top regression and sampled relational checks only',
    }
    report_path = out / 'production_report.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'status': report['status'], 'report': str(report_path), 'native_tools_launched': 0}))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
