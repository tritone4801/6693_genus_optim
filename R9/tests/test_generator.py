#!/usr/bin/env python3
"""Fail-closed source/manifest tests; HDL integration is run separately."""
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("r9_generator", ROOT / "rtl_tools" / "generate.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


class GeneratorGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_identity_preserves_all_source_bytes(self):
        target = self.root / "identity"
        manifest = gen.generate(gen.BUNDLED_GOLDEN, target, {"candidate_id": "identity"})
        self.assertEqual(manifest["changed_files"], [])
        self.assertEqual(gen.verify_manifest(target)["proof_scope"], "same_state")
        for name in gen.SOURCE_HASHES:
            self.assertEqual((target / "sources" / name).read_bytes(),
                             (gen.BUNDLED_GOLDEN / name).read_bytes())

    def test_altered_golden_refused_before_output(self):
        source = self.root / "golden"
        shutil.copytree(gen.BUNDLED_GOLDEN, source)
        with (source / "sha256_core.v").open("a") as f:
            f.write("\n// unauthorized source drift\n")
        with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
            gen.generate(source, self.root / "output", {"candidate_id": "guard"})
        self.assertFalse((self.root / "output").exists())

    def test_unknown_fields_and_inconsistent_queue_refused(self):
        bad = [
            {"candidate_id": "x", "typo": 1},
            {"candidate_id": "x", "transforms": {"retiming": "on"}},
            {"candidate_id": "x", "transforms": {"t1_add": "extreme"}},
            {"candidate_id": "x", "transforms": {"w_schedule": "queue"}},
            {"candidate_id": "x", "transforms": {"w_schedule": "rotate16"}},
            {"candidate_id": "x", "transforms": {"w_schedule": "rotate16", "w_read": "decoded"}},
            {"candidate_id": "x", "transforms": {"w_read": "head"}},
            {"candidate_id": "../escape"},
        ]
        for candidate in bad:
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                gen.normalize_spec(candidate)

    def test_candidate_tamper_rejected(self):
        target = self.root / "candidate"
        gen.generate(gen.BUNDLED_GOLDEN, target, {"candidate_id": "test", "transforms": {"w_add": "balanced"}})
        path = target / "sources" / "sha256_w_mem.v"
        path.write_text(path.read_text().replace("w_new = (d1 + w_9) + (d0 + w_0);", "w_new = 0;"))
        with self.assertRaisesRegex(ValueError, "Candidate bytes"):
            gen.verify_manifest(target)

    def test_existing_directory_is_never_overwritten(self):
        target = self.root / "trial"
        target.mkdir()
        sentinel = target / "keep.txt"
        sentinel.write_text("preserve")
        with self.assertRaisesRegex(ValueError, "already exists"):
            gen.generate(gen.BUNDLED_GOLDEN, target, {"candidate_id": "x"})
        self.assertEqual(sentinel.read_text(), "preserve")

    def test_manifest_cannot_substitute_core_for_complete_top(self):
        target = self.root / "top_guard"
        gen.generate(gen.BUNDLED_GOLDEN, target, {"candidate_id": "top_guard"})
        path = target / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["candidate"]["top"] = "sha256_core"
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Full wrapper top"):
            gen.verify_manifest(target)

    def test_persisted_spec_cannot_disagree_with_manifest(self):
        target = self.root / "spec_guard"
        gen.generate(gen.BUNDLED_GOLDEN, target, {"candidate_id": "spec_guard"})
        path = target / "spec.json"
        persisted = json.loads(path.read_text())
        persisted["transforms"]["w_read"] = "decoded"
        path.write_bytes(gen.canonical(persisted))
        with self.assertRaisesRegex(ValueError, "Persisted spec.json"):
            gen.verify_manifest(target)

    def test_queue_has_strict_full_top_proof_requirement(self):
        target = self.root / "queue"
        result = gen.generate(gen.BUNDLED_GOLDEN, target, {
            "candidate_id": "queue", "transforms": {"w_schedule": "queue", "w_read": "head"}})
        self.assertEqual(result["proof_scope"], "full_top_sequential")
        self.assertFalse(result["standalone_w_equivalence_claimed"])
        self.assertEqual(result["formal_status"], "not_run")
        self.assertEqual(result["golden"]["role"], "immutable_original")
        self.assertEqual(result["candidate"]["role"], "synthesis_input")
        gen.verify_manifest(target)

    def test_rotate16_matches_reference_and_requires_full_top(self):
        target = self.root / "rotate16"
        manifest = gen.generate(gen.BUNDLED_GOLDEN, target, {
            "candidate_id": "rotate16", "transforms": {"w_schedule": "rotate16", "w_read": "head"}})
        self.assertEqual(manifest["proof_scope"], "full_top_sequential")
        self.assertFalse(manifest["standalone_w_equivalence_claimed"])
        self.assertEqual(manifest["changed_files"], ["sha256_w_mem.v"])
        self.assertEqual(gen.sha256((target / "sources/sha256_w_mem.v").read_bytes()),
                         "475b7db931087adceac94d84d945625caece3fe0719f30382cd162597e37010a")
        gen.verify_manifest(target)
        manifest["proof_scope"] = "same_state"
        (target / "manifest.json").write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "proof scope"):
            gen.verify_manifest(target)

    def test_rotate_boundary_mutation_rejected_even_with_updated_file_hash(self):
        target = self.root / "rotate_bad"
        manifest = gen.generate(gen.BUNDLED_GOLDEN, target, {
            "candidate_id": "rotate16", "transforms": {"w_schedule": "rotate16", "w_read": "head"}})
        source = target / "sources/sha256_w_mem.v"
        source.write_bytes(source.read_bytes().replace(b"(w_ctr_reg < 16) ?", b"(w_ctr_reg < 15) ?"))
        for record in manifest["candidate"]["files"]:
            if record["file"] == "sources/sha256_w_mem.v":
                record["sha256"] = gen.sha256(source.read_bytes())
        (target / "manifest.json").write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, "Candidate bytes"):
            gen.verify_manifest(target)

    def test_native_source_identity_is_path_independent_and_shared(self):
        first = self.root / 'first'
        second = self.root / 'second'
        spec = {'candidate_id': 'rotate16', 'transforms': {'w_schedule': 'rotate16', 'w_read': 'head'}}
        a = gen.generate(gen.BUNDLED_GOLDEN, first, spec)
        b = gen.generate(gen.BUNDLED_GOLDEN, second, spec)
        self.assertEqual(a['candidate']['native_sources_sha256'], b['candidate']['native_sources_sha256'])
        self.assertEqual(a['candidate']['native_sources_sha256'], gen._identity.source_manifest(first / 'sources')['sha256'])
        self.assertNotEqual(a['golden']['native_sources_sha256'], a['candidate']['native_sources_sha256'])


if __name__ == "__main__":
    unittest.main(verbosity=2)
