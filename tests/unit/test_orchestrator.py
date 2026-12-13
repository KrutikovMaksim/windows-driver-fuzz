import argparse
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('lab',ROOT/'scripts/lab.py')
lab=importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

class OrchestratorTests(unittest.TestCase):
    def test_failed_campaign_preserves_manifest_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)
            import shutil
            shutil.copytree(ROOT/'config',dest/'config')
            shutil.copytree(ROOT/'fuzz/corpus',dest/'fuzz/corpus')
            with patch.object(lab,'ROOT',dest), patch.object(lab,'tool',side_effect=RuntimeError('missing tool')):
                with self.assertRaisesRegex(RuntimeError,'missing tool'):
                    lab.campaign(argparse.Namespace(mode='libfuzzer',profile='coverage',seconds=1))
            run=next((dest/'results').iterdir())
            m=json.loads((run/'manifest.json').read_text())
            self.assertEqual(m['status'],'failed')
            self.assertFalse(m['saturation_proven'])
            self.assertTrue((run/'reports/report.md').exists())
            for path,sha in m['artifacts'].items():
                self.assertEqual(lab.digest(run/path),sha)

    def test_no_profiles_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError,'No raw'):
                lab.coverage(Path(tmp),'coverage')

    def test_uninstrumented_fuzzer_rejected(self):
        with self.assertRaises(ValueError):
            lab.campaign(argparse.Namespace(mode='libfuzzer',profile='regular',seconds=1))

    def test_skip_coverage_cannot_hide_libfuzzer_coverage(self):
        with self.assertRaisesRegex(ValueError,'only supported for IOCTL'):
            lab.campaign(argparse.Namespace(mode='libfuzzer',profile='coverage',seconds=1,skip_user_coverage=True))

    @unittest.skipUnless(lab.os.name=='nt','Windows IOCTL orchestration')
    def test_portable_ioctl_needs_no_build_tools_and_persists_input(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)
            shutil.copytree(ROOT/'config',dest/'config')
            shutil.copytree(ROOT/'fuzz/corpus',dest/'fuzz/corpus')
            (dest/'vm').mkdir(); (dest/'vm/.lab-vm').write_text('test fixture')
            for name in ('unit_tests.exe','ioctl_client.exe'):
                path=dest/'build/asan-coverage'/name
                path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(b'fixture')
            path=dest/'build/driver/FuzzTemplate.sys'
            path.parent.mkdir(parents=True); path.write_bytes(b'fixture')
            with patch.object(lab,'ROOT',dest), patch.object(lab,'tool',side_effect=AssertionError('build tool requested')), \
                 patch.object(lab,'call') as calls, patch.object(lab.time,'monotonic',side_effect=[0,0,2]):
                lab.campaign(argparse.Namespace(mode='ioctl',profile='asan-coverage',seconds=1,skip_user_coverage=True))
            run=next((dest/'results').iterdir())
            m=json.loads((run/'manifest.json').read_text())
            self.assertEqual(m['status'],'completed')
            self.assertEqual(m['executions'],1)
            self.assertFalse(m['user_coverage_collected'])
            self.assertFalse((run/'coverage/coverage.json').exists())
            last=calls.call_args_list[-1]
            self.assertEqual(Path(last.args[0][0]).name,'ioctl_client.exe')
            case=Path(last.args[0][2])
            self.assertTrue(case.exists())
            record=json.loads((run/'logs/cases.jsonl').read_text())
            self.assertEqual(record['sha256'],lab.digest(case))

if __name__=='__main__': unittest.main()
