"""Build BagronLab's standard libraries with one shared version."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib


ROOT = Path(__file__).resolve().parent.parent
DESCRIPTOR = ROOT / 'discentra_central' / 'package.toml'


def _read_descriptor() -> tuple[str, str, list[str], str]:
    try:
        descriptor = tomllib.loads(DESCRIPTOR.read_text(encoding='utf-8'))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise RuntimeError(f'Cannot read suite descriptor {DESCRIPTOR}: {error}') from error
    package = descriptor.get('package', {})
    suite = descriptor.get('suite', {})
    if not isinstance(package, dict) or not isinstance(suite, dict):
        raise RuntimeError('The suite descriptor has invalid sections.')
    name = package.get('name')
    version = package.get('version')
    filename = package.get('file')
    libraries = suite.get('libraries')
    if (
        not isinstance(name, str)
        or not name
        or not isinstance(version, str)
        or not version
        or not isinstance(filename, str)
        or Path(filename).name != filename
        or Path(filename).suffix.lower() != '.bgsuite'
        or not isinstance(libraries, list)
        or not libraries
        or any(not isinstance(item, str) or not item for item in libraries)
        or len({item.casefold() for item in libraries}) != len(libraries)
    ):
        raise RuntimeError('The suite descriptor must declare a name, version, artifact and unique libraries.')
    for library in libraries:
        if Path(library).name != library or library in {'.', '..'} or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', library):
            raise RuntimeError(f'Unsafe suite component name: {library}')
        if not (ROOT / library / 'main.bg').is_file():
            raise RuntimeError(f'The suite component source is missing: {library}/main.bg')
    return name, version, libraries, filename


def _run(command: list[str], *, env: dict[str, str]) -> None:
    subprocess.run(command, cwd=ROOT, env=env, check=True)


def _ordered_components(libraries: list[str]) -> list[str]:
    """Build dependencies from every target branch before their consumers."""
    members = set(libraries)
    dependencies = {}
    for name in libraries:
        source = (ROOT / name / 'main.bg').read_text(encoding='utf-8-sig')
        declared = set(re.findall(r'^\s*library\s+(\w+)\b', source, re.MULTILINE))
        omitted = {item for item in declared - members if (ROOT / item / 'main.bg').is_file()}
        if omitted:
            raise RuntimeError(f'{name} requires suite component(s) omitted from package.toml: {", ".join(sorted(omitted))}')
        dependencies[name] = declared & members
    ordered: list[str] = []
    remaining = list(libraries)
    while remaining:
        ready = [name for name in remaining if dependencies[name] <= set(ordered)]
        if not ready:
            raise RuntimeError(f'Cyclic standard-library dependencies: {", ".join(remaining)}')
        ordered.extend(ready)
        remaining = [name for name in remaining if name not in ready]
    return ordered


def _publish(staged: dict[Path, Path], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.standard-publish.', dir=output_dir) as temporary:
        backup_dir = Path(temporary)
        backups: dict[Path, Path] = {}
        published: list[Path] = []
        try:
            for source, destination in staged.items():
                if destination.is_symlink():
                    raise RuntimeError(f'Refusing to overwrite symbolic link: {destination}')
                if destination.exists() and not destination.is_file():
                    raise RuntimeError(f'Output is not a regular file: {destination}')
                if destination.exists():
                    backup = backup_dir / f'{len(backups)}-{destination.name}'
                    os.replace(destination, backup)
                    backups[destination] = backup
                os.replace(source, destination)
                published.append(destination)
        except Exception:
            for destination in reversed(published):
                destination.unlink(missing_ok=True)
            for destination, backup in reversed(tuple(backups.items())):
                if backup.exists():
                    os.replace(backup, destination)
            raise


def build(
    *,
    bagron: str,
    output_dir: Path,
    only: list[str] | None = None,
) -> list[Path]:
    executable = shutil.which(bagron)
    if executable is None:
        raise RuntimeError(f'Bagron executable not found: {bagron}')
    bagron = executable
    name, version, libraries, suite_filename = _read_descriptor()
    libraries = _ordered_components(libraries)
    if only is not None:
        unknown = set(only) - set(libraries)
        if unknown:
            raise RuntimeError(f'Unknown suite component(s): {", ".join(sorted(unknown))}')
        libraries = only

    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    outputs: dict[Path, Path] = {}

    with tempfile.TemporaryDirectory(prefix='.standard-build.', dir=output_dir) as temporary:
        work = Path(temporary)
        components_dir = work / 'components'
        components_dir.mkdir()
        if only is None:
            isolated_root = work / 'bagron-root'
            isolated_libs = isolated_root / 'libs'
            isolated_libs.mkdir(parents=True)
            env['BAGRON_ROOT'] = str(isolated_root)

        for library in libraries:
            artifact = components_dir / f'{library}.lib'
            _run(
                [
                    bagron,
                    'library',
                    '--v1',
                    str(ROOT / library),
                    '-o',
                    str(artifact),
                    '--name',
                    library,
                    '--version',
                    version,
                ],
                env=env,
            )
            _run([bagron, 'verify', str(artifact)], env=env)
            if only is None:
                shutil.copy2(artifact, isolated_libs / artifact.name)

        if only is None:
            suite_artifact = work / suite_filename
            _run(
                [
                    bagron,
                    'package',
                    'pack-suite',
                    name,
                    '--version',
                    version,
                    '--components',
                    str(components_dir),
                    '--output',
                    str(suite_artifact),
                ],
                env=env,
            )
            outputs[suite_artifact] = output_dir / suite_filename
        for library in libraries:
            artifact = components_dir / f'{library}.lib'
            outputs[artifact] = output_dir / artifact.name

        _publish(outputs, output_dir)

    return list(outputs.values())


def main(default_only: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bagron', default='bagron', help='Bagron CLI executable')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'build')
    parser.add_argument(
        '--only',
        nargs='+',
        help='Build selected individual .lib files only; do not generate or publish the Central suite.',
    )
    args = parser.parse_args()
    paths = build(
        bagron=args.bagron,
        output_dir=args.output_dir,
        only=args.only if args.only is not None else default_only,
    )
    print('Built:')
    for path in paths:
        print(f'  {path}')


if __name__ == '__main__':
    main()
