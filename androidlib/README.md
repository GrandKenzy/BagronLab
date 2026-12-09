# androidlib

Native Android target support for Bagron.

This directory contains the Android ABI layer. Bagron accepts these explicit
Android triples:

- `aarch64-linux-android<api>`
- `x86_64-linux-android<api>`

The current modules expose byte input/output, process termination and
anonymous virtual-memory mapping. Keep the implementation target-native;
do not make `linuxbl`'s x86_64 Linux syscall numbers the Android default.

The current bootstrap also exposes anonymous read/write mapping and unmapping
through Bionic. The ARM64/API 35 source is the first validated baseline; the
x86-64 triple must be compiled and checked before publishing a second package.

The process module exports `Exit(status)` and `trap()`: the former uses the
caller-provided status, while the latter terminates with status `134` for an
unrecoverable contract violation.

Android libraries currently require an explicit full LLVM triple, including
the API level. Do not add a portable `Arch "auto"` declaration here until the
compiler has a package-level policy for selecting an Android ABI and API.

## Current Bagron declarations

The native boundary uses `extern "C" "c":` for Android Bionic. Bionic is
retained as the NDK-supported platform ABI, with its existing `-1` error
convention; these functions do not use desktop glibc. A raw syscall layer would
require separate architecture-specific implementations and error translation.
The package remains AArch64/API 35; it does not advertise a validated x86_64
variant.
