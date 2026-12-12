# Complete standard-library integration

Use the installed `bagron` CLI, with the library interoperability fixes in
Bagron 0.1.1 development, on the native Windows or Linux host:

```text
python -m unittest discover -s tests_aggressive/standard -v
python -m unittest discover -s tests_aggressive/platform_libraries -v
```

The first command builds all twelve components and the suite, then compiles
consumers with strict ownership and runs them in private temporary directories.
Set `STANDARD_ARTIFACTS` to the directory from a fresh `build_standard.py` run
to test those exact artifacts without rebuilding. Do not point it at stale
or foreign-host packages.

Coverage includes all component exports, independent SHA-256/HMAC/CRC/FNV
vectors, mathematical and numeric regressions, memory copy and allocation,
anonymous and file-backed mappings, binary file round trips, path operations,
UTF-8 strings, dates and clocks, stdin/stdout and process arguments.

Linux runs five X11 window, mouse, close and keyboard programs under a private
Xvfb display. Install Xvfb and `x11-xkb-utils`, or set `XVFB` to a compatible
executable with its dependencies and compiled-in `xkbcomp` path available.
Linux consumers also require X11 and libcurl for the
platform package's existing optional native modules.

WSLg may expose a read-only `/tmp/.X11-unix`. The WSL validation uses a private
mount namespace with a temporary filesystem at that path, then runs the tests
as the normal user. It does not change WSLg's shared socket directory.

The platform runner separately covers memory ownership, native argument and
clock bridges, directory-buffer bounds, and Android AArch64/API 35 ELF output.
Set `ANDROID_NDK_HOME` or `ANDROID_NDK_ROOT` for that compilation. Android
execution requires a connected device or emulator and is not implied by the
ELF check. Other portable packages are built for their host, not retargeted
to Android by this runner.

These tests and fixtures are intentionally outside `tests/`. Run them using
the explicit commands above; quick unittest discovery in `tests/` does not
include native compilation, executables or graphical checks.

## Validation on 2026-12-10

All twelve components and the distribution archive were rebuilt independently
on Windows x64 and Ubuntu WSL x64. Both installed 0.1.0 compilers included the
minimal library interoperability and array-initializer fixes from Bagron's
0.1.1 development commits `414a8fb` and `144fe55`.

| Check | Result |
| --- | --- |
| Windows standard runner | 12 passed; X11 skipped because it requires Linux |
| Linux standard runner | 13 passed, including all five X11 programs |
| Windows platform runner | 4 passed, including Android AArch64/API 35 ELF compilation |
| Compiler `vnma test` | 87 tests, 2 skipped, no failures |
| Compiler `tests/light` (28 files run individually) | 432 tests, 3 skipped, no failures |
| Compiler class boundaries, classes/never, private members and extern regressions | 84 passed |

The 603 compiler tests include five platform-specific skips. Each light test
file was run separately because the runner has a fixed 300-second invocation
limit. The complete aggressive compiler directory was not run; the four
listed files cover the compiler changes made for this migration.

The Windows packages copied to root `build/` are byte-identical to the tested
artifacts. Hostutils synchronized the local Central catalog from that archive.
Archive SHA-256 values:

```text
Windows aff5051d74256bfe9bf988da58c0c1136f2e7e13c7ae83c534709e34b13b1e35
Linux   2a6d496f1cadb12a505ee776e619b7e9eb1e73e1f1e7b560aabb161441b71348
```

Android used NDK 30.0.16248370. No device or emulator was connected, so Android
runtime execution was not tested. The other components were validated on
their Windows/Linux hosts; this run does not claim Android portability for
the entire suite.

## Validation on 2026-12-12

Standard 0.1.1 was rebuilt on native Windows x64 and Ubuntu WSL x64 with
Bagron's generic inference and type selection changes. The new IO fixtures
cover every supported print type, integer limits, const character arrays,
borrowed buffers, embedded NUL bytes, empty lines, and an output larger than
the 4096-byte buffer. An unsupported floating-point value fails compilation.

| Check | Result |
| --- | --- |
| Windows standard runner | 14 passed; X11 skipped |
| Linux standard runner | 15 passed, including X11 |
| Compiler quick `tests/` | 87 tests, 2 skipped |
| Compiler generic, array, ownership, class and extern native regressions | 61 passed |
| Compiler installer tests (`tests/light/test_installer.py`) | 38 passed, 1 skipped |
| Compiler prepared-release tests (`tests/light/test_release_payload.py`) | 11 passed |

The compiler's combined `tests/light` run encountered Windows temporary-file
cleanup errors in installer tests. Those installer and prepared-release files
passed separately. The other light tests and the targeted native regressions
passed. The full aggressive compiler directory and Android runtime were not
executed for this IO change.

The Windows artifacts in root `build/` match the tested packages byte for
byte; hostutils refreshed the local Central metadata. The Linux packages are
kept in `build/io-generics-validation/linux-final/` for host-specific checks.
Archive SHA-256 values:

```text
Windows 1bfad166dd252447d84bab81311bd5c37f32cd74b5cd3940cec53d1a3547d550
Linux   26b59da7831a73cea256504061e02b6ae5d2c4a9a4c213836dc82059d4bfc101
```

## Unified suite validation on 2026-12-12

The closed `package.toml` list rebuilt twelve independent components under
version 1.2.0 on Windows and Linux. The generated JSON catalog and tracked
Windows archive agree on version, members, size and SHA-256. The former
generated Central TOMLs are no longer part of this repository.

| Check | Result |
| --- | --- |
| Manifest and catalog quick tests | 3 passed |
| Windows standard runner | 14 passed, X11 skipped |
| Linux standard runner | 15 passed, including X11 |
| Windows platform runner | 4 passed, including Android AArch64 ELF |
| Linux platform runner | 2 passed; Android NDK and Windows runtime checks skipped |

The source suite is built for each host separately. No Android device runtime
was exercised. The CI workflow installs an NDK on Linux so its Android ELF
check runs without that local skip.
