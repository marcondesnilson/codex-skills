import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/flutter-cache-manager.py'


class Cache(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'pubspec.yaml').write_text('dependencies:\n  flutter:\n    sdk: flutter\n')
        self.cache = self.root / '.dart_tool/flutter_build'
        self.entries = []
        for i in range(12):
            folder = self.cache / f'{i:032x}'
            folder.mkdir(parents=True)
            (folder / 'app.dill').write_bytes(b'x' * 1024)
            self.entries.append(folder)

    def call_tool(self, *args, code=0):
        result = subprocess.run([sys.executable, str(SCRIPT), '--limit-mib', '0.01',
                                 '--target-mib', '0.005', *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout

    def test_plan_and_retention(self):
        extra = self.cache / 'other'
        extra.mkdir()
        self.assertIn('candidatos=2', self.call_tool('--dry-run'))
        self.assertEqual(len(list(self.cache.iterdir())), 13)
        self.call_tool('--clean', '--exclusive')
        self.assertTrue(extra.exists())
        self.assertEqual(sum(p.exists() for p in self.entries), 10)

    def test_guards(self):
        self.call_tool('--clean', code=2)
        (self.cache.parent / 'flutter-agent.lock').mkdir()
        self.call_tool('--exclusive', '--clean', code=2)
        self.assertTrue(all(p.exists() for p in self.entries))

    def test_link(self):
        (self.entries[0] / 'link').symlink_to(self.root / 'pubspec.yaml')
        self.call_tool('--exclusive', '--clean', code=2)
        self.assertTrue((self.root / 'pubspec.yaml').exists())

    def test_invalid_project(self):
        (self.root / 'pubspec.yaml').unlink()
        self.call_tool('--status', code=2)

    def test_build_exit(self):
        self.call_tool('--run', sys.executable, '-c', 'raise SystemExit(7)', code=7)
        self.call_tool('--status')

    def test_age_and_recent_file(self):
        for folder in self.entries:
            os.utime(folder / 'app.dill', (1, 1))
            os.utime(folder, (1, 1))
        (self.entries[0] / 'app.dill').touch()
        self.call_tool('--limit-mib', '100', '--clean', '--exclusive')
        self.assertTrue(self.entries[0].exists())
        self.assertEqual(sum(p.exists() for p in self.entries), 10)

    def test_nested_agent(self):
        self.call_tool('--run', sys.executable, str(SCRIPT), '--clean', '--exclusive', code=2)
        self.assertTrue(all(p.exists() for p in self.entries))

    def test_automatic(self):
        self.call_tool('--exclusive', '--run', sys.executable, '-c', 'pass')
        self.assertEqual(sum(p.exists() for p in self.entries), 10)
