"""Fast checks for the closed standard-library manifest."""

from pathlib import Path
import hashlib
import json
import tempfile
import unittest
from unittest.mock import patch

from scripts import build_standard


class SuiteManifestTests(unittest.TestCase):
    def test_published_catalog_matches_the_closed_suite(self):
        name, version, libraries, filename = build_standard._read_descriptor()
        catalog = json.loads((build_standard.ROOT / 'discentra_central/manifest.json').read_text(encoding='utf-8'))
        self.assertEqual({name}, set(catalog['packages']))
        package = catalog['packages'][name]
        self.assertEqual(version, package['version'])
        self.assertEqual('suite', package['format'])
        self.assertEqual(filename, package['file'])
        self.assertEqual(set(libraries), set(package['components']))
        archive = (build_standard.ROOT / 'build' / filename).read_bytes()
        self.assertEqual(len(archive), package['size_bytes'])
        self.assertEqual(hashlib.sha256(archive).hexdigest(), package['sha256'])

    def test_omitted_local_dependency_fails_before_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('first', 'second'):
                (root / name).mkdir()
            (root / 'first' / 'main.bg').write_text('library second as Dep\n', encoding='utf-8')
            (root / 'second' / 'main.bg').write_text('', encoding='utf-8')
            with patch.object(build_standard, 'ROOT', root):
                with self.assertRaisesRegex(RuntimeError, 'omitted from package.toml'):
                    build_standard._ordered_components(['first'])

    def test_manifest_rejects_parent_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            descriptor = root / 'package.toml'
            descriptor.write_text(
                '[package]\nname = "standard"\nversion = "1.2.0"\n'
                'file = "standard.bgsuite"\n[suite]\nlibraries = ["../outside"]\n',
                encoding='utf-8',
            )
            with patch.object(build_standard, 'ROOT', root), patch.object(build_standard, 'DESCRIPTOR', descriptor):
                with self.assertRaisesRegex(RuntimeError, 'Unsafe suite component'):
                    build_standard._read_descriptor()


if __name__ == '__main__':
    unittest.main()
