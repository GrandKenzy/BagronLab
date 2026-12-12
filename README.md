# BagronLab

BagronLab is the developer laboratory for Bagron libraries, target APIs,
experiments, and integration examples. The Bagron compiler repository remains
the source of truth for the language, compiler, frontend, backend, and general
language documentation.

This repository intentionally excludes the experimental `net/` and `Brixel/`
projects from this cleanup. The `string/` library now keeps its complete text,
alphabet, and hexadecimal API in `string/main.bg`. The root `build/` directory
is the single clean location for
all precompiled `lib1` packages; source modules and library documentation
remain outside it.

## Goals

- Build Bagron-owned target libraries without making libc or C wrappers the
  default foundation.
- Keep Linux raw compatibility in `linuxbl/` and native Windows ABI
  declarations in `windows/`.
- Develop higher-level libraries such as `os/`, `io/`, `time/`, `mem/`,
  `mmap/`, and `string/` on top of those target layers.
- Keep experiments reproducible for Bagron and VSIX development.

## Repository layout

| Directory | Responsibility |
| --- | --- |
| `linuxbl/` | Linux x86_64 raw syscalls and shared Linux constants, with optional native environment, DNS, curl and X11 modules. |
| `windows/` | Native Microsoft x64 ABI modules plus Windows GUI helpers: `kernel32`, `user32`, `gdi32`, `comctl32`, sockets, and more. |
| `androidlib/` | Native Android ABI layer reserved for Android-specific runtime operations. |
| `os/` | Cross-platform file and path operations built on `linuxbl` and `windows`. |
| `io/` | Standard text and byte input/output helpers. |
| `time/` | Standard time and clock helpers. |
| `mem/` | Portable, checked byte-array and buffer operations. |
| `mmap/` | Native anonymous virtual-memory mapping and page protection. |
| `x11gui/` | Linux AMD64 X11 graphical backend (Xlib): windows, events, drawing and button hit-testing. |
| `string/` | String and character-array helpers, including `alphabet`. |
| `hashlib/` | Hashing algorithms implemented in Bagron. |
| `math/` | Numerical algorithms: roots, trig, statistics, number theory, interpolation and geometry. |
| `types/` | Reusable type experiments and integer helpers. |
| `standard` | Semantic Central group that installs the independent standard `.lib` components together. |
| `build/` | Precompiled, validated `lib1` packages ready for consumers. |
| `docs/` | Documentation specific to laboratory libraries. |

## Tooling

`standard` 0.1.1 simplifies output to `IO.print(value)` and
`IO.println(value)`, with inferred text, character, boolean and integer types.
The former typed `print_*` exports are replaced by these two functions.
Use `IO.write_byte`, `IO.write_chars` or `IO.write_buffer` for raw bytes.
This version requires Bagron's 0.1.1 development generic inference and
compile-time type selection. See `docs/standard/README.md` for examples.

Use the installed Bagron compiler from this repository:

```text
bagron <source.bg> -o <output> [--execute]
```

Do not use the compiler repository entry point `vnma` for laboratory
projects. Build and validate a module with the installed `bagron` command.
Keep every precompiled library in the root `build/` directory. Do not leave
published output packages in source trees or nested build caches. Libraries now
consume global libraries directly (library windows as Win, library linuxbl as
Gnu) from the compiler canonical `libs/` directory, keeping library
repositories clean without local nested `libs/` directories.

## Central integration (`discentra_central/`)

As a hosting monorepo for the standard library group, `BagronLab` centralizes

package declarations and cryptographic manifests under `discentra_central/`:

- `discentra_central/package.toml`: The single Central identity, `standard`, its shared version, and component list.

- `discentra_central/packages.toml`: One Central package entry for `standard`.

- `discentra_central/manifest.toml`: Integrity metadata for the distribution archive.

> [!NOTE]
> All twelve components use the current Bagron compiler-member and explicit
> ABI syntax. Use a compiler with the shared-native-declaration, module import
> and constructor array-forwarding fixes from development version 0.1.1. Author attribution remains
> "Discentra Community".

## Library packages

`lib1` is the recommended package format for each BagronLab library component. It preserves
validated Bagron source, frontend metadata, symbols, and the information needed
for consumers to inspect and revalidate the package:

```text
bagron library --v1 <library-source> -o <library>.lib \
    --name <Name> --version <version>
```

For example:

```text
bagron library --v1 linuxbl -o build/linuxbl.lib \
    --name linuxbl --version <standard-version>
```

Use `lib2` only when a compiled, target-specific package is explicitly needed.

Build the complete group with one shared version:

```text
python scripts/build_standard.py
bagron build --hostutils --dry-run
bagron package install standard
```

The `.bgsuite` archive is a Central transport envelope; installed components
remain independent files such as `libs/string.lib` and `libs/windows.lib`.
Central publishes only the semantic package `standard`. Synchronizing hostutils
updates local metadata and does not upload or publish a release.

The Central package `standard` contains these independent components:

- `androidlib`, `linuxbl`, and `windows` - canonical native targets.
- `io`, `mem`, `mmap`, `os`, `string`, and `time` - cross-platform runtime helpers.
- `hashlib`, `math`, and `x11gui` - portable or target-specific libraries.

`standard` is a Central group name, not a compiler library or a source tree.
Its distribution archive is only a transport envelope; after installation,
each component remains a separate `.lib` file with its own import name.
`types/`, `net/`, and `Brixel/` are not members of this group.

Build on the intended Windows or Linux host: conditional source packages
record that host's selected target. Android's native component retains its
explicit AArch64/API 35 target. A suite built for Windows is not a Linux
or Android build of every portable component.

## Integration tests

Run `python -m unittest discover -s tests_aggressive/standard -v` to rebuild
the suite in isolation and execute its native contracts. Run
`python -m unittest discover -s tests_aggressive/platform_libraries -v`
for the native platform boundaries and the Android ELF check. The detailed
requirements and coverage are in `tests_aggressive/standard/README.md`.
Native fixtures are outside `tests/`; ordinary unittest discovery there
does not build executables or start graphical applications.


## API documentation and VSIX support

Every exposed function documents its contract inside its body, immediately
below the signature. Use English first, a comment-only separator, then Spanish:

```bg
public func read_bytes(...) bool:
    ; EN : Reads bytes from the caller-owned buffer.
    ;
    ; ES : Lee bytes desde el buffer propiedad del llamador.
    ...
```

Document the contract, ownership, units, error result, target limitations, and
whether the function is unsafe. Keep library-specific API documentation under
`docs/<library>/`; do not move it into the general Bagron documentation.

## Native boundaries

`linuxbl` and `windows` are the canonical target boundaries:

- `linuxbl` communicates with Linux through raw x86_64 syscalls.
- `windows` communicates with Windows through public native DLL ABIs.
- Higher-level modules should consume those libraries instead of redeclaring
  ABI functions with local `extern` blocks.
- C and libc wrappers remain optional interoperability mechanisms, not the
  default implementation strategy for Bagron libraries.

For `os`, `path.bg` performs path analysis and normalization without opening
descriptors, while `file.bg` owns file and directory operations. Target clauses
belong in each library's `main.bg`; modules inherit the selected target.

## Documentation map

- `docs/linuxbl/` documents Linux compatibility APIs.
- `docs/windows/` documents the Windows native API.
- `docs/string/` documents the consolidated string API and alphabet constants.
- `docs/standard/` documents the Central group, shared version, and installation.

When adding a library, create its documentation directory under `docs/` and
keep the public API, target assumptions, ownership rules, and validation
commands there.

## Mem library (0.1.0)

`mem/` now provides portable, allocation-free buffer and byte-array
utilities, including checked fill, zero, copy, overlap-safe moves,
comparisons, search, reverse, and byte[]/buffer[] conversion. The original
microbenchmark was moved to `mem/benchmarks/`.

Use `python scripts/build_standard.py` to build every component with the shared
version and create `build/standard.bgsuite`. Component helper scripts build one
individual `.lib` using that same version; they do not update Central metadata.
See `docs/mem/README.md` and `tests_aggressive/standard/fixtures/mem/README.md` for contracts and tests.

## mmap library (0.1.0)

`mmap/` now contains a portable `Mapping` class for anonymous private
virtual-memory pages with checked byte/buffer access, read-only protection,
read/write restoration, and explicit release.

Linux uses `linuxbl` (`mmap`/`munmap`/`mprotect`); Windows uses
`VirtualAlloc`/`VirtualFree`/`VirtualProtect` through `windows`.
The native helpers live in the respective platform libraries, not in `mmap`.
The Linux AMD64 runtime passed the regression suite, and the Windows x64
package and regression executable now pass on the native host.
The unified build writes `build/mmap.lib` with the other components.
See `docs/mmap/README.md` and `tests_aggressive/standard/fixtures/mmap/README.md`.

## Windows GUI helpers

`windows/` is the Windows x64 native layer and now also exports the high-level
window, event-loop, controls, drawing, dialog and text helpers. Native DLL
declarations remain in `windows/modules/user32.bg`, `windows/modules/gdi32.bg`,
`windows/modules/comctl32.bg` and `windows/modules/kernel32.bg`; the GUI
helpers in `gui_*.bg` consume those declarations through module imports.

The name `guilib` remains reserved for a future cross-platform facade. A native
Windows smoke test exists at `examples/windows_gui/message_box.bg`. Build and
verify `windows.lib` on native Windows x64 before distributing it; the WNDPROC
callback ABI still needs a runtime test.
## x11gui backend

`x11gui/` implements an Xlib-based GUI backend on Linux AMD64 and corresponds
to the Windows GUI helpers exported by `windows` on Windows x64. It uses
`linuxbl/modules/x11_{display,events,draw}.bg` for native ABI declarations;
`x11gui` itself declares no external functions.
The backend opens X11 windows, renders basic shapes and text, handles mouse
clicks and WM_DELETE_WINDOW, and provides blocking or non-blocking event loops.
It was compiled and tested under Xvfb with Bagron 1.1.4 and the local PIC
workaround. See `docs/x11gui/README.md` and `tests_aggressive/standard/fixtures/x11gui/`.

`guilib` remains reserved for the future platform-neutral facade. Native
Wayland support is **not** implemented yet. `linuxbl` and `x11gui` remain independent `.lib` components in the
`standard` Central group.

## x11gui keyboard support (source update)

`x11gui` now handles X11 KeyPress/KeyRelease through `Window.wait()` and
`Window.poll()`, exposing keycode, KeySym, modifier masks and the first
Latin-1 byte of `XLookupString`. The `keyboard.bg` module defines special
keys and Shift/Ctrl/Mod1 helpers. The existing window, pointer and drawing
interfaces are preserved.

See `docs/x11gui/README.md` and `tests_aggressive/standard/fixtures/x11gui/README.md`. Tested with
Bagron 1.1.4 on Linux AMD64 under Xvfb, including two keyboard integration
tests and the previous graphical regressions. Native Wayland and Unicode text
input remain future work.

## Math library
The existing `math` library now includes checked integer arithmetic,
deterministic uint64 primality, modular arithmetic, statistics, inverse
trigonometry, geometry, hyperbolic functions, IEEE-754 classification and
domain-checked wrappers for legacy functions. The existing API was
preserved; `usqrt` now handles the maximum uint64 boundary safely.

Build with `python scripts/build_math.py`, or build the complete group with
`python scripts/build_standard.py`. Run the Bagron tests in `tests_aggressive/standard/fixtures/math/`.
See `docs/math/README.md` for API details, limitations and compatibility.
