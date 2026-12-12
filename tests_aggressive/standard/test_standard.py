"""Native integration checks for every standard-suite component.

Run explicitly: python -m unittest discover -s tests_aggressive/standard -v
STANDARD_ARTIFACTS may point to a freshly built suite to avoid rebuilding it.
"""
from __future__ import annotations

import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).with_name('fixtures')
sys.path.insert(0, str(ROOT))
from scripts.build_standard import build, _read_descriptor


class StandardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bagron = shutil.which('bagron')
        if cls.bagron is None:
            raise RuntimeError('An installed bagron compiler is required on PATH.')
        cls.temporary = tempfile.TemporaryDirectory(prefix='bagron-standard-')
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.work = Path(cls.temporary.name)
        cls.libs = cls.work / 'libs'
        cls.libs.mkdir()
        cls.env = dict(os.environ, BAGRON_ROOT=str(cls.work))
        artifacts = os.environ.get('STANDARD_ARTIFACTS')
        if artifacts:
            cls.artifacts = Path(artifacts).resolve()
        else:
            cls.artifacts = cls.work / 'artifacts'
            build(bagron=cls.bagron, output_dir=cls.artifacts)
        _, cls.version, cls.members, cls.suite_name = _read_descriptor()
        for name in cls.members:
            shutil.copy2(cls.artifacts / f'{name}.lib', cls.libs)

    @classmethod
    def cli(cls, *args):
        result = subprocess.run([cls.bagron, *map(str, args)], cwd=cls.work, env=cls.env,
                                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
        if result.returncode:
            raise AssertionError(result.stdout + result.stderr)
        return result.stdout

    def compile(self, relative):
        directory = self.work / relative.replace('/', '_').replace('.bg', '')
        directory.mkdir(exist_ok=True)
        source = directory / 'main.bg'
        shutil.copy2(FIXTURES / relative, source)
        executable = directory / ('program.exe' if os.name == 'nt' else 'program')
        self.cli(source, '-o', executable, '--strict-ownership')
        return executable, directory

    def run_fixture(self, relative, *, args=(), input=None, expected=None):
        executable, directory = self.compile(relative)
        if relative == 'mmap/file_backed.bg':
            (directory / 'mmap').mkdir(exist_ok=True)
            shutil.copy2(FIXTURES / 'mmap/main.bg', directory / 'mmap/main.bg')
        result = subprocess.run([str(executable), *args], cwd=directory, env=self.env,
                                input=input, capture_output=True, timeout=30)
        self.assertEqual(0, result.returncode, f'{relative}: {result.stdout!r} {result.stderr!r}')
        if expected is not None:
            self.assertEqual(expected, result.stdout.replace(b'\r\n', b'\n'))

    def test_all_component_packages(self):
        for name in self.members:
            with self.subTest(component=name):
                artifact = self.libs / f'{name}.lib'
                self.cli('verify', artifact)
                info = json.loads(self.cli('inspect', artifact))
                self.assertEqual(name, info['manifest']['name'])
                self.assertEqual(self.version, info['manifest']['version'])
                self.assertTrue(info['exports'], name)
        with zipfile.ZipFile(self.artifacts / self.suite_name) as archive:
            manifest = json.loads(archive.read('suite.json'))
            self.assertEqual(_read_descriptor()[0], manifest['name'])
            self.assertEqual(self.version, manifest['version'])
            self.assertEqual(set(self.members), {item['name'] for item in manifest['components']})
            for item in manifest['components']:
                payload = archive.read(item['file'])
                self.assertEqual((self.libs / f"{item['name']}.lib").read_bytes(), payload)
                self.assertEqual(item['sha256'], hashlib.sha256(payload).hexdigest())
                self.assertEqual(item['size_bytes'], len(payload))

    def test_hash_vectors(self):
        self.run_fixture('hashlib/main.bg')

    def test_math(self):
        self.run_fixture('math/main.bg')

    def test_math_numeric(self):
        self.run_fixture('math/numeric.bg')

    def test_memory(self):
        self.run_fixture('mem/main.bg')

    def test_anonymous_mapping(self):
        self.run_fixture('mmap/main.bg')

    def test_file_mapping(self):
        self.run_fixture('mmap/file_backed.bg')

    def test_files_and_paths(self):
        self.run_fixture('os/main.bg')

    def test_utf8_strings(self):
        self.run_fixture('string/main.bg')

    def test_dates_and_clocks(self):
        self.run_fixture('time/main.bg')

    def test_io_input_output(self):
        self.run_fixture('io/native.bg', input=b'test\n', expected=b'Hola\ntest\n')

    def test_io_arguments(self):
        self.run_fixture('io/args.bg', args=('suite-argument',), expected=b'suite-argument\n')

    def test_io_generic_printing(self):
        expected = (
            'head|Z|true|false\náβ\n'
            '-128\n-32768\n-2147483648\n-9223372036854775808\n-9223372036854775808\n'
            '255\n65535\n4294967295\n18446744073709551615\n18446744073709551615\n255\n0\n'
            'array\nconst\nend\n\n\n\nbuf\nBuf\nBuf\0\n\0A\0B\n'
        ).encode('utf-8') + b'x' * 4100 + b'\n'
        self.run_fixture('io/printing.bg', expected=expected)

    def test_io_rejects_unsupported_print_type(self):
        with self.assertRaisesRegex(AssertionError, 'IO.print: unsupported type'):
            self.compile('io/unsupported.bg')

    @unittest.skipUnless(sys.platform == 'linux', 'X11 runtime requires Linux')
    def test_x11_events_and_keyboard(self):
        xvfb = os.environ.get('XVFB') or shutil.which('Xvfb')
        if not xvfb:
            self.skipTest('Install Xvfb or set XVFB to its executable')
        with tempfile.TemporaryFile() as display_file, tempfile.TemporaryFile() as errors:
            server = subprocess.Popen([xvfb, '-displayfd', str(display_file.fileno()), '-ac',
                                       '-screen', '0', '800x600x24'], env=self.env,
                                      pass_fds=(display_file.fileno(),), stderr=errors)
            try:
                import time
                for _ in range(100):
                    display_file.seek(0)
                    display = display_file.read().strip()
                    if display or server.poll() is not None:
                        break
                    time.sleep(0.05)
                errors.seek(0)
                self.assertTrue(display, errors.read().decode(errors='replace'))
                env = dict(self.env, DISPLAY=':' + display.decode())
                for name in ('smoke', 'click', 'close', 'keyboard', 'keyboard_poll'):
                    with self.subTest(fixture=name):
                        executable, directory = self.compile(f'x11gui/{name}.bg')
                        process = subprocess.Popen([str(executable)], cwd=directory, env=env,
                                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        try:
                            helper = None
                            if name in ('click', 'close'):
                                helper = [sys.executable, str(FIXTURES / 'x11gui/send_event.py'), '--event', name]
                                if name == 'close':
                                    helper += ['--title', 'Bagron close test']
                            elif name.startswith('keyboard'):
                                helper = [sys.executable, str(FIXTURES / 'x11gui/send_keyboard.py'),
                                          '--mode', 'poll' if name.endswith('_poll') else 'sequence']
                            if helper:
                                result = subprocess.run(helper, env=env, capture_output=True, timeout=15)
                                self.assertEqual(0, result.returncode, result.stderr)
                            stdout, stderr = process.communicate(timeout=20)
                            self.assertEqual(0, process.returncode, (stdout, stderr))
                        finally:
                            if process.poll() is None:
                                process.kill()
                                process.communicate()
            finally:
                server.terminate()
                server.wait(timeout=10)


if __name__ == '__main__':
    unittest.main()
