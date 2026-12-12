# Changelog 1.2.0

## Unified distribution

- All libraries in the `standard` suite share version 1.2.0 and are distributed
  together from one package declaration. They keep their individual import names.
- Installation and API guidance now live in one BagronLab library guide.

## Generic standard output

- `io.print(value)` and `io.println(value)` infer the value's type. They accept
  chains, borrowed character arrays and buffers, characters, booleans and the
  built-in integers, including `isize`, `usize` and `byte`.
- Replace `print_int(value, false)`, `print_chars(value, false)` and the other
  typed print variants with `print(value)`; use `println(value)` for a newline.
  The old typed print names have been removed. Explicit calls such as
  `print<int32>(value)` remain available.
- `println` emits one newline even for empty text. Character arrays and buffers
  stop at NUL within their bounds; `write_*` retain their exact byte contracts.
  Unsupported printable types are rejected during compilation.
- Standard suite 1.2.0 requires the generic inference and type-selection
  features in Bagron 0.1.1 development.

## Standard library migration

- Migrate `hashlib`, `io`, `math`, `mem`, `mmap`, `os`, `string`, `time` and
  `x11gui` to current Bagron declarations and compiler members. Array callers
  continue to pass their data directly, without length/size metadata arguments.
- Build the complete `standard` suite with a shared version and dependencies
  built before their consumers. Use a compiler containing the library
  interoperability and constructor array-forwarding corrections from
  Bagron 0.1.1 development.
- `os.close_file(handle)` on Windows consumes the opaque handle; do not reuse
  it after closing. The `File.close()` class method remains idempotent.
- Standard output uses the current Windows stdout endpoint after redirection.
- Standard input/output preserve the process-owned lifetime of Windows
  standard handles under strict ownership checks.
- Linux `write` accepts a read-only source pointer.

## Windows

- The `windows` library now provides the Windows GUI window, event-loop,
  controls, drawing, dialog, and text helpers.
- The standalone `win32gui` package has been removed; existing Windows GUI
  consumers should import these helpers from `windows`.

## Process arguments

- `windows` and `linuxbl` now expose the native Bagron process-argument
  bridge without depending on a C runtime.
- `io` now exports `arg_count()` and `arg_copy(index, buffer)`. The buffer's
  declared array length is used as the safe copy capacity, and the result
  excludes the terminating NUL byte.

## Memory mapping

- `mmap` now provides `Mapping.open_file(path, size)` for read-only,
  file-backed mappings on Windows and Linux. The native backend releases its
  temporary file handle after creating the view, and `close()` releases the
  active view.

## Platform library migration

- Rename `gnulibrary` to `linuxbl`. Update imports to `library linuxbl as Linux`
  and rebuild dependent packages; the old package name is not an alias.
- Migrate Linux, Windows and Android native declarations to the current
  explicit ABI syntax. Array APIs obtain length and element size from compiler
  members without metadata parameters in user calls.
- Preserve all platform exports when building packages on a different host.
- `windows.release(region)` consumes its allocation descriptor. Reusing or
  releasing it again is rejected, including with `--strict-ownership`.
- Android retains its Bionic-backed AArch64/API 35 input/output, process and
  memory APIs.
- Linux directory enumeration reads the native record length correctly and
  accepts a name buffer that fits the filename and terminating NUL exactly.
