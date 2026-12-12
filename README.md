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

`standard` 1.2.0 simplifies output to `IO.print(value)` and
`IO.println(value)`, with inferred text, character, boolean and integer types.
The former typed `print_*` exports are replaced by these two functions.
Use `IO.write_byte`, `IO.write_chars` or `IO.write_buffer` for raw bytes.
This version requires Bagron's 0.1.1 development generic inference and
compile-time type selection. See `docs/README.md` for examples.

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

`discentra_central/package.toml` is the only TOML in this repository. It declares
the `standard` package, the shared version and the exact component list.
`discentra_central/manifest.json` holds generated integrity metadata for Central.
Folders absent from the TOML are excluded from the suite and CI artifacts.

> [!NOTE]
> All twelve components use the current Bagron compiler-member and explicit
> ABI syntax. Use a compiler with the shared-native-declaration, module import
> and constructor array-forwarding fixes from development version 0.1.1. Author attribution remains
> "Discentra Community".

## Library packages

`lib1` is the package format for each BagronLab library component. It preserves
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
`types/`, `Diagnostics/`, `net/`, and `Brixel/` are not members of this group.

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
whether the function is unsafe. Keep all library API documentation together in `docs/README.md`, separate from the compiler language documentation.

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

## Library guide

The public API, platform contracts and installation instructions for every distributed component are collected in [`docs/README.md`](docs/README.md). Add new public APIs there. Native validation commands are in `tests_aggressive/standard/README.md`.
