"""Software fixtures test evidence parsing; they never claim RTL execution."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from genus_random import functional as f

ROOT=Path(__file__).resolve().parents[1]


def positive_log(manifest):
    lines=[f'SHA_FUNC_BEGIN cases={len(manifest["cases"])}',
           'SHA_FUNC_RESET kind=boot','SHA_FUNC_RESET kind=clean']
    for case in manifest['cases']:
        index=case['index'];mode=case['mode'];count=len(case['blocks'])
        lines.append(f'SHA_FUNC_CASE_BEGIN index={index} mode={mode} blocks={count}')
        if case['reset_kind']:
            kind={1:'idle',2:'mid',3:'after'}[case['reset_kind']]
            if kind=='mid':lines.append(f'SHA_FUNC_RESET_ABORT case={index} accepted=1')
            lines.append('SHA_FUNC_RESET kind='+kind)
        lines.extend(f'SHA_FUNC_BLOCK case={index} index={block} accepted=1 wait_cycles=68' for block in range(count))
        digest=case['expected_digest']+('deadbeef' if mode==224 else '')
        lines.append(f'SHA_FUNC_CASE index={index} mode={mode} blocks={count} digest={digest} cycles={count*200}')
    lines.extend('SHA_FUNC_PROTOCOL name='+name for name in f.PROTOCOL_CHECKS)
    lines.append(f'SHA_FUNC_DONE cases={len(manifest["cases"])} blocks={manifest["coverage"]["blocks"]} protocol=12 mismatches=0 cycles=300000')
    return '\n'.join(lines)+'\n'


class FunctionalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp_root=ROOT/'runs/software_test_tmp';temp_root.mkdir(parents=True,exist_ok=True)
        cls.temp=tempfile.TemporaryDirectory(dir=temp_root)
        cls.base=Path(cls.temp.name);tool=cls.base/'fixture_tool'
        tool.write_text('Explicit software parser fixture; not a simulator.\n')
        cls.prepared=f.prepare(ROOT,cls.base/'prepared',{'family':'verilator','executable':str(tool),
            'version':'software fixture','inputs':[f.bound(tool)],'software_fixture':True})
        cls.manifest=json.loads(Path(cls.prepared['manifest']['path']).read_text())
        cls.text=positive_log(cls.manifest)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def parse(self,text=None,execution=None,negative=False,prepared=None):
        log=self.base/(self._testMethodName+'.log');log.write_text(self.text if text is None else text)
        return f.parse_receipt(log,prepared or self.prepared,execution or {
            'execution_status':'completed','exit_code':0,'elapsed_seconds':1},negative=negative)

    def test_padding_and_original_message_oracle(self):
        self.assertEqual(f.padded_blocks(b'abc')[0],
            '61626380'+'00'*52+'0000000000000018')
        self.assertEqual([len(f.padded_blocks(b'a'*n)) for n in (55,56,63,64,1024)],[1,2,2,2,17])
        for n in f.LENGTHS:
            message=bytes(i%256 for i in range(n));padded=b''.join(bytes.fromhex(x) for x in f.padded_blocks(message))
            self.assertEqual(padded[-8:],(n*8).to_bytes(8,'big'))
            self.assertEqual(padded[:n],message);self.assertEqual(padded[n],0x80)
        abc=next(x for x in self.manifest['cases'] if x['id']=='known_abc_sha256')
        self.assertEqual(abc['expected_digest'],'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
        self.assertNotEqual(abc['expected_digest'],hashlib.sha256(bytes.fromhex(abc['blocks'][0])).hexdigest())

    def test_actual_upstream_and_official_nist_anchors(self):
        message,ref=f.upstream_nine_block(ROOT)
        self.assertEqual(len(message),541);self.assertEqual(ref['blocks'],9)
        self.assertEqual(ref['sha256'],'7758a30bbdfc9cd92b284b05e9be9ca3d269d3d149e7e82ab4a9ed5e81fbcf9d')
        records,binding=f.nist_cases(ROOT)
        self.assertEqual(len(records),14);self.assertEqual(binding['archive']['sha256'],f.NIST_SHA256)
        for mode,row in records:self.assertEqual(getattr(hashlib,'sha'+str(mode))(row['message']).hexdigest(),row['expected'])

    def test_suite_exact_counts_and_persisted_determinism(self):
        manifest=self.manifest
        self.assertEqual(len(manifest['cases']),371)
        self.assertEqual(manifest['coverage']['per_mode'],{'256':186,'224':185})
        self.assertEqual(set(manifest['coverage']['random_per_mode_seed'].values()),{64})
        repeated=f.build_manifest(ROOT)
        self.assertEqual(manifest['cases'],repeated['cases'])
        for case in manifest['cases']:
            message=bytes.fromhex(case['message_hex'])
            self.assertEqual(len(message),case['length_bytes'])
            self.assertEqual(case['expected_digest'],getattr(hashlib,'sha'+str(case['mode']))(message).hexdigest())

    def test_complete_receipt_and_sha224_extra_word(self):
        report=self.parse()
        self.assertEqual(report['status'],'passed',report['diagnostics'])
        self.assertEqual(report['executed_blocks'],self.manifest['coverage']['blocks'])
        self.assertEqual(len(report['sha224_extra_words']),185)
        self.assertEqual(set(x['word7'] for x in report['sha224_extra_words']),{'deadbeef'})
        path=f.dump(self.base/'fixture_receipt.json',report)
        with self.assertRaisesRegex(ValueError,'Software fixtures'):f.verify_receipt(path)
        self.assertEqual(f.verify_receipt(path,allow_software_fixture=True)['status'],'passed')

    def test_zero_exit_missing_completion_skipped_or_unparsed_record_invalid(self):
        variants=[self.text.rsplit('SHA_FUNC_DONE',1)[0],self.text.replace('SHA_FUNC_CASE_BEGIN index=12 ', 'SHA_FUNC_CASE_BEGIN index=13 ',1),
                  self.text+'SHA_FUNC_FUTURE passed=1\n',self.text+'SHA_FUNC_CASE index=bad\n']
        for text in variants:
            with self.subTest(text=text[-100:]):self.assertEqual(self.parse(text)['status'],'invalid')

    def test_timeout_and_watchdog_are_not_pass_or_digest_counterexample(self):
        self.assertEqual(self.parse(execution={'execution_status':'timeout','exit_code':-15,'elapsed_seconds':600})['status'],'invalid')
        report=self.parse(self.text.split('SHA_FUNC_CASE_BEGIN index=1 ')[0]+'SHA_FUNC_FAIL code=completion_watchdog case=1 limit=256\n')
        self.assertEqual(report['status'],'invalid');self.assertEqual(report['functional_status'],'unverified')

    def negative_log(self):
        manifest=json.loads(Path(self.prepared['negative_manifest']['path']).read_text());index=manifest['negative_control']['case_index']
        text=self.text.split(f'SHA_FUNC_CASE_BEGIN index={index} ')[0]
        case=manifest['cases'][index];old=manifest['negative_control']['original_expected_digest']
        text+=f'SHA_FUNC_CASE_BEGIN index={index} mode={case["mode"]} blocks={len(case["blocks"])}\n'
        text+=f'SHA_FUNC_BLOCK case={index} index=0 accepted=1 wait_cycles=68\n'
        text+=f'SHA_FUNC_FAIL code=digest case={index} word=0 expected={case["expected_digest"][:8]} observed={old[:8]}\n'
        return text

    def test_negative_is_actual_one_bit_expected_answer_failure(self):
        execution={'execution_status':'tool_error','exit_code':1,'elapsed_seconds':1}
        text=self.negative_log();report=self.parse(text,execution,negative=True)
        self.assertEqual(report['status'],'negative_control_detected',report['diagnostics'])
        for changed,ex in ((text,{**execution,'exit_code':0}),(text.replace('code=digest','code=completion_watchdog'),execution),
                           (text.replace('observed=ba7816bf','observed=00000000'),execution),
                           (text,{**execution,'execution_status':'timeout'})):
            self.assertEqual(self.parse(changed,ex,negative=True)['status'],'invalid')

    def test_changed_runtime_input_invalidates_reusable_receipt(self):
        prepared=copy.deepcopy(self.prepared);runtime=self.base/'transient_runtime';runtime.write_text('v1')
        prepared['simulator']['inputs'].append(f.bound(runtime));runtime.write_text('v2')
        report=self.parse(prepared=prepared)
        self.assertEqual(report['status'],'invalid');self.assertIn('input bytes changed',report['diagnostics'][0])

    def test_actual_build_binding_and_argv_are_required(self):
        prepared=copy.deepcopy(self.prepared);prepared['simulator'].pop('software_fixture')
        self.assertEqual(self.parse(prepared=prepared)['status'],'invalid')
        binary=Path(prepared['positive_argv'][0]);binary.parent.mkdir();binary.write_bytes(b'explicit software binary fixture')
        execution={'execution_status':'completed','exit_code':0,'elapsed_seconds':1,'argv':prepared['build_argv']}
        built=f.bind_build(prepared,execution)
        run={'execution_status':'completed','exit_code':0,'elapsed_seconds':1,'argv':built['positive_argv']}
        self.assertEqual(self.parse(execution=run,prepared=built)['status'],'passed')
        self.assertEqual(self.parse(execution={**run,'argv':built['negative_argv']},prepared=built)['status'],'invalid')
        binary.write_bytes(b'changed');self.assertEqual(self.parse(execution=run,prepared=built)['status'],'invalid')


class FunctionalRunnerTests(unittest.TestCase):
    def setUp(self):
        temp_root=ROOT/'runs/software_test_tmp';temp_root.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=temp_root);self.base=Path(self.temp.name)
        spec=importlib.util.spec_from_file_location('functional_runner',ROOT/'verification/run_functional.py')
        self.runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.runner)
        self.root=self.base/'project';(self.root/'runs').mkdir(parents=True)
        (self.root/'runs/bootstrap.json').write_text(json.dumps({'session_id':'unit_test_admission'}))
        event={'event':'phase_started','phase':'admission','session_id':'unit_test_admission',
               'protocol':f.PROTOCOL,'started_utc':1000,'deadline_utc':22600,'allowance_s':21600}
        (self.root/'runs/ledger.jsonl').write_text(json.dumps(event)+'\n')
        self.tool=self.base/'verilator';self.tool.write_text('software tool fixture')
        self.source=self.base/'source';(self.source/'bin').mkdir(parents=True)
        (self.source/'bin/verilator_bin').write_text('software tool fixture')
    def tearDown(self):self.temp.cleanup()

    def test_fixed_central_deadline_and_failed_version_stop_without_build(self):
        calls=[]
        def fake(argv,**kwargs):
            calls.append((argv,kwargs));directory=kwargs['output_dir'];directory.mkdir()
            (directory/'stdout.log').write_text('not the required version\n');(directory/'stderr.log').write_text('')
            return {'execution_status':'completed','exit_code':0,'elapsed_s':0.1,'argv':argv,
                    'remaining_owned':[],'stdout_path':str(directory/'stdout.log'),'stderr_path':str(directory/'stderr.log')}
        with patch.object(self.runner,'VERILATOR',self.tool),patch.object(self.runner,'VERILATOR_SOURCE',self.source):
            result=self.runner.run(self.root,self.base/'result',phase_deadline=1500,clock=lambda:1100,runner=fake)
        self.assertEqual(result['status'],'invalid');self.assertEqual(len(calls),1)
        self.assertEqual(result['central_deadline_utc'],1440)
        self.assertEqual(calls[0][1]['phase_deadline'],1500)
        self.assertEqual(calls[0][1]['stage_cap_s'],340)
        self.assertEqual(result['steps']['version']['elapsed_seconds'],0.1)
        events=[json.loads(line) for line in (self.root/'runs/ledger.jsonl').read_text().splitlines()]
        self.assertEqual(sum(row['event']=='phase_started' for row in events),1)
        self.assertEqual(sum(row['event']=='phase_heartbeat' for row in events),1)

    def test_original_phase_deadline_cannot_be_extended(self):
        def never(*args,**kwargs):self.fail('Native runner must not start')
        result=self.runner.run(self.root,self.base/'result',phase_deadline=22601,clock=lambda:1100,runner=never)
        self.assertEqual(result['status'],'invalid')
        self.assertIn('cannot exceed',result['diagnostics'][0])

    def test_output_is_fresh_and_expired_phase_never_starts(self):
        def never(*args,**kwargs):self.fail('Native runner must not start')
        result=self.runner.run(self.root,self.base/'result',phase_deadline=1150,clock=lambda:1100,runner=never)
        self.assertEqual(result['status'],'invalid');self.assertFalse(result['committed_before_deadline'])
        with self.assertRaises(FileExistsError):self.runner.run(self.root,self.base/'result',clock=lambda:1100,runner=never)

    def test_only_existing_active_seed47_finalization_can_replace_admission(self):
        ledger=self.root/'runs/ledger.jsonl'
        with ledger.open('a') as stream:
            stream.write(json.dumps({'event':'phase_finished','phase_id':'unit_test_admission','ended_utc':1200,'status':'closed'})+'\n')
            stream.write(json.dumps({'event':'phase_started','phase':'finalize_47','phase_id':'finalize_47','seed':47,
                'protocol':f.PROTOCOL,'started_utc':1200,'deadline_utc':4800,'allowance_s':3600})+'\n')
        def never(*args,**kwargs):self.fail('Expired central deadline must not start a process')
        result=self.runner.run(self.root,self.base/'final',phase_id='finalize_47',phase_deadline=1350,clock=lambda:1300,runner=never)
        self.assertEqual(result['phase_id'],'finalize_47');self.assertEqual(result['original_phase_deadline_utc'],4800)
        self.assertEqual(result['central_deadline_utc'],1290);self.assertEqual(result['status'],'invalid')
        for phase in ('missing','finalize_29'):
            result=self.runner.run(self.root,self.base/phase,phase_id=phase,clock=lambda:1300,runner=never)
            self.assertEqual(result['status'],'invalid')
        result=self.runner.run(self.root,self.base/'default_closed',clock=lambda:1300,runner=never)
        self.assertEqual(result['status'],'invalid');self.assertIn('not active',result['diagnostics'][0])


if __name__=='__main__':unittest.main()
