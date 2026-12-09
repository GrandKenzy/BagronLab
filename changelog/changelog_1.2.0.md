# Changelog 1.2.0

## Windows

- The `windows` library now provides the Windows GUI window, event-loop,
  controls, drawing, dialog, and text helpers.
- The standalone `win32gui` package has been removed; existing Windows GUI
  consumers should import these helpers from `windows`.

## Process arguments

- `windows` and `gnulibrary` now expose the native Bagron process-argument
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
