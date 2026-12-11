"""Compile real platform packages and exercise their native consumer contracts."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).with_name('fixtures')


class PlatformMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bagron = shutil.which('bagron')
        if not cls.bagron:
            raise RuntimeError('Install bagron and add it to PATH.')
        cls.temporary = tempfile.TemporaryDirectory(prefix='bagron-platform-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work = Path(cls.temporary.name)
        cls.env = dict(os.environ, BAGRON_ROOT=str(cls.work))
        cls.libs = cls.work / 'libs'
        cls.libs.mkdir()
        descriptor = tomllib.loads((ROOT / 'discentra_central/package.toml').read_text('utf-8'))
        version = descriptor['package']['version']
        for name in ('linuxbl', 'windows', 'androidlib'):
            cls.run_cli('library', '--v1', str(ROOT / name), '-o', str(cls.libs / f'{name}.lib'),
                        '--name', name, '--version', version)
            cls.run_cli('verify', str(cls.libs / f'{name}.lib'))

    @classmethod
    def run_cli(cls, *arguments, success=True):
        result = subprocess.run([cls.bagron, *arguments], cwd=ROOT, env=cls.env,
                                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=180)
        if success and result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        return result

    def compile_fixture(self, name, *, success=True):
        # Keep generated IR, objects and extracted sources outside the fixtures.
        source = self.work / name
        shutil.copy2(FIXTURES / name, source)
        output = self.work / (source.stem + ('.exe' if sys.platform == 'win32' else ''))
        result = self.run_cli(str(source), '-o', str(output), '--strict-ownership', success=success)
        return result, output

    def test_exports_survive_cross_host_packaging(self):
        expected = {
            'linuxbl': {'process_arg_count', 'frequency', 'vm_map_rw', 'X11PollInput', 'OpenTcpHost'},
            'windows': {'process_arg_count', 'frequency', 'release', 'VirtualAlloc'},
            'androidlib': {'Read', 'Write', 'MapReadWrite', 'Unmap', 'Exit', 'trap'},
        }
        for name, names in expected.items():
            with self.subTest(library=name):
                info = json.loads(self.run_cli('inspect', str(self.libs / f'{name}.lib')).stdout)
                self.assertEqual(name, info['manifest']['name'])
                self.assertTrue(names <= {symbol['name'] for symbol in info['exports']})

    @unittest.skipUnless(sys.platform in ('win32', 'linux'), 'Native Windows or Linux host required')
    def test_native_arguments_memory_clocks_and_array_bounds(self):
        _, output = self.compile_fixture('native.bg')
        directory = self.work / "directory"
        directory.mkdir()
        (directory / "a").touch()
        result = subprocess.run([str(output)], cwd=directory, capture_output=True, timeout=20)
        self.assertEqual(0, result.returncode, result.stderr)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows runtime required')
    def test_release_consumes_exactly_once(self):
        _, output = self.compile_fixture('windows_release.bg')
        self.assertEqual(0, subprocess.run([str(output)], cwd=ROOT, timeout=20).returncode)
        rejected, _ = self.compile_fixture('windows_double_release.bg', success=False)
        self.assertNotEqual(0, rejected.returncode)
        self.assertIn('region', rejected.stderr)
        self.assertIn('closed', rejected.stderr)

    @unittest.skipUnless(os.environ.get('ANDROID_NDK_HOME') or os.environ.get('ANDROID_NDK_ROOT'),
                         'ANDROID_NDK_HOME or ANDROID_NDK_ROOT required')
    def test_android_aarch64_elf(self):
        source = self.work / 'android.bg'
        shutil.copy2(ROOT / 'tests_aggressive/standard/fixtures/androidlib/main.bg', source)
        output = self.work / 'android-smoke'
        self.run_cli(str(source), '-o', str(output))
        header = output.read_bytes()[:20]
        self.assertEqual(b'\x7fELF\x02\x01', header[:6])
        self.assertEqual(183, int.from_bytes(header[18:20], 'little'))


if __name__ == '__main__':
    unittest.main()
