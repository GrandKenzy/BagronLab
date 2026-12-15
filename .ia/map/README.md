# Platform libraries

- `linuxbl/` replaces `gnulibrary/`; its canonical memory implementation is
  `modules/system.bg`. `modules/memory.bg` imports those same functions to
  avoid two implementations and duplicate public symbols.
- `windows/` uses the `system` ABI. `memory.release` consumes an opaque
  allocation; raw `VirtualFree` remains borrowed because it also supports
  decommit without releasing the reservation.
- `androidlib/` currently targets AArch64/API 35 and uses Android's Bionic ABI.
  This migration preserves its public contract and does not claim x86_64
  package compatibility or replace Bionic with raw Linux syscalls.
- Each platform module declares its System explicitly. Current Bagron lib1
  packaging normalizes an omitted module System to the build host, and can
  otherwise omit foreign-target modules from its export table. Arch remains
  inherited from the package entry point.
- Array contracts use `.<len>` and `.<size>`; compiler metadata parameters
  are no longer part of the source signatures.
- Consumers select the renamed package in their `main.bg`; documentation and
  Central descriptors follow the same name. All standard components now use
  compiler members instead of metadata parameters and `#endif` for conditions.
- Tests: `tests_aggressive/platform_libraries/README.md`. Native compilation
  is intentionally excluded from the quick `tests/` tree.

## Standard libraries

`sync/main.bg` es la fuente de la `sync.lib` que distribuye el instalador de
Bagron en `libs/`; su versión fijada se empaqueta de forma reproducible en
`Bagron/resources/standard/sync.lib`. Usa `library atomics` para la capacidad
mínima del core y expone la API con declaraciones `@atomic_*`. No está en la
lista cerrada de componentes de Central `standard`: su actualización sigue
la instalación del compilador. Una `ulibs/sync.lib` del usuario sustituye el
nombre sin modificar la copia estándar.

`scripts/build_standard.py` orders components by dependencies in every target
branch, builds against isolated packages and publishes only after the full
suite is valid. `tests_aggressive/standard` owns the native fixtures and runner;
it covers portable APIs on Windows/Linux and X11 under a private Xvfb display.
`discentra_central/package.toml` is the only TOML and the closed component list;
`manifest.json` records generated package integrity for Central. Unlisted
source folders are not distributed. CI builds the list on Windows and Linux,
with an Android NDK ELF check on Linux.
The Windows `os.close_file` wrapper consumes its opaque handle. `File.close`
retains its idempotent class API. Output obtains a fresh borrowed stdout handle
for each native write, so it also follows process redirection.

`io` holds Windows standard streams in private `mold` views: their handles
belong to the process and must not be closed by individual reads or writes.
Windows `File` also keeps its ABI handle in a private view, with lifetime
managed by its `closed` flag, `close()` and `__deletion__`. The compiler does
not infer those method effects as a field ownership proof; the wrapper's
idempotent native close is therefore tested at runtime. The view must not be
copied into a second independent file owner.

The compiler must include the 0.1.1 development fixes for module-local function
lookup, repeated aliases and ABI-compatible shared extern declarations.
Array constructors also require the initializer forwarding correction:
their parameter storage and hidden length remain available inside calls
made by field initializers, including `super` and `__frontend__`.
Portable lib1 manifests currently record the packaging host, so build and test
the suite separately on Windows and Linux; do not label one host's archive as
an Android build of its portable components.

## Generic output

`io/modules/output.bg` exposes `print<T>` and `println<T>` with Bagron's
argument inference and compile-time `type_is` selection. Formatting remains
native Bagron code; the compiler has no IO-specific formatting intrinsic.
Private formatters preserve the distinct isize/usize conversion contracts.
`write_byte`, `write_chars` and `write_buffer` remain the explicit byte APIs.
The old public `print_*` names were removed with the user's approval.
Generic array/buffer parameters borrow storage and preserve hidden lengths;
unsupported types produce a `compile_error` diagnostic. The standard native
runner checks exact output, integer boundaries, NUL handling, buffer reuse,
empty lines and flushing across the 4096-byte output buffer.

## Native dependencies

Linux memory/files/process primitives remain raw syscalls. Existing optional
environment/DNS, curl and X11 modules preserve their external ABIs. Current
package loading can link these dependencies even when a consumer only uses
some exports; the Linux smoke therefore requires libc, libcurl and X11.
Android keeps Bionic for the NDK-supported ABI and existing error semantics;
a Bagron-owned syscall layer is a separate implementation, not a prerequisite
for migrating source declarations. Windows continues to use native DLLs.
