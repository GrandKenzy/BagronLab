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
  Central descriptors follow the same name. Other portable libraries still
  need their own syntax migration before rebuilding the whole standard suite.
- Tests: `tests_aggressive/platform_libraries/README.md`. Native compilation
  is intentionally excluded from the quick `tests/` tree.

## Native dependencies

Linux memory/files/process primitives remain raw syscalls. Existing optional
environment/DNS, curl and X11 modules preserve their external ABIs. Current
package loading can link these dependencies even when a consumer only uses
some exports; the Linux smoke therefore requires libc, libcurl and X11.
Android keeps Bionic for the NDK-supported ABI and existing error semantics;
a Bagron-owned syscall layer is a separate implementation, not a prerequisite
for migrating source declarations. Windows continues to use native DLLs.
