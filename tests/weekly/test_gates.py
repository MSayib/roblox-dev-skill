import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/e2e'))
sys.path.insert(0, str(ROOT / 'tools/skill-test'))
import run_evals
import run_static


class GateTests(unittest.TestCase):
    def test_option_value_matching_id(self):
        args = run_evals.parse_args(['out', '1', '3', '600', '--parallel', '3', '--timeout', '600'])
        self.assertEqual(args.ids, [1, 3, 600])

    def test_empty_or_failed_agent_is_not_a_negative_pass(self):
        with tempfile.TemporaryDirectory() as d, patch('subprocess.run') as run:
            for code, output in [(0, ''), (1, '{"type":"result","result":"error"}'),
                                 (0, '{"type":"result","is_error":true,"result":"error"}')]:
                run.return_value = subprocess.CompletedProcess([], code, output, '')
                rec = run_evals.run_one(dict(id=1, prompt='x', should_trigger=False), d, 1)
                self.assertTrue(rec['error'])

    def test_empty_suite_or_analyzer_failure(self):
        with tempfile.TemporaryDirectory() as d, patch('run_static.find_luau_lsp', return_value='stub'):
            path = Path(d)
            (path / 'defs').mkdir()
            for level in ('None', 'PluginSecurity'):
                (path / 'defs' / f'globalTypes.{level}.d.luau').touch()
            manifest = path / 'manifest.json'
            manifest.write_text('[]')
            with self.assertRaisesRegex(SystemExit, 'empty manifest'):
                run_static.main([d, '--strict'])
            (path / 'blocks').mkdir()
            (path / 'blocks/test.luau').write_text('print(1)')
            manifest.write_text(json.dumps([dict(id='test', directives={}, file='test.md', line=1)]))
            with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 1, '', 'bad defs')):
                with self.assertRaisesRegex(SystemExit, 'luau-lsp failed'):
                    run_static.main([d, '--strict'])
