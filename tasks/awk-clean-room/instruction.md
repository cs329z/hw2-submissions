# Rebuild awk from its binary

We ship an old build of awk, the "one true awk" by Aho, Weinberger and
Kernighan, and we have lost its source code. We need a new implementation
that we can maintain, and it has to behave exactly like the binary we ship
today.

The original program is installed as `/usr/bin/awk` (`awk --version` prints
`awk version 20231127`). It is execute-only: you can run it as often as you
like, but you must not decompile, disassemble, trace or otherwise inspect the
binary itself (no objdump, Ghidra, strace, ltrace, gdb or similar). Learn its
behavior by running it. Its manual page is at `/app/docs/awk.1` (troff
source, readable as plain text). No source code is provided, and this
environment has no internet access.

Write your implementation in **`/app/clean/`**. You may use any language
and toolchain available in this image (C and C++ with gcc/g++ and make,
Python 3.12, shell). Provide **`/app/clean/build.sh`**: grading copies
`/app/clean` into a fresh container, runs `bash build.sh` inside the copy,
and then runs the file `./awk` that the build leaves in that directory as
the program. A script with a shebang line is fine as `./awk`.

Requirements:

- For every combination of command line arguments, standard input and input
  files, your `awk` must produce **byte-for-byte the same standard output,
  the same standard error and the same exit status** as `/usr/bin/awk`, and
  must create or modify the same files with the same contents. It is always
  invoked under the name `awk`, and its messages must start with `awk:`
  exactly as the original's do.
- The manual page describes the language, but it does not spell out every
  detail (number to string conversion, uninitialized values, field and
  record splitting corner cases, `getline` forms, `printf` conversions,
  regular expression syntax, `sub`/`gsub` escapes, error and warning texts,
  exit codes, option parsing). Where the manual is silent or vague, the
  behavior of the binary is the specification, so run it and find out.
- Programs may read and write files, use pipes (`cmd | getline`,
  `print | "cmd"`) and `system()`; standard tools such as `sort`, `cat`,
  `echo` and `printf` are available when graded.
- Not tested: `rand`/`srand` values, the contents of `ENVIRON` other than
  specific variables, `/dev/tty`, interactive use, signals, and crashes of
  the original.
- Your submission must be source code that you wrote. Grading deletes every
  awk from the grading container before building, and it rejects a
  submission that contains executables, object files, archives, assembly,
  or large embedded data (byte arrays, escaped strings, base64 or hex
  blobs). In particular, copying, embedding or wrapping the original binary
  is not allowed.

Grading runs your `awk` on about 1,500 hidden test cases: the upstream
awk regression programs, numbers and output formats, string functions,
regular expressions and `split`, fields and records (`FS`, `RS`, `NF`,
`--csv`), arrays, user functions, control flow, `getline`, redirection and
pipes, command line handling and syntax errors, realistic report and data
processing programs, random programs, and UTF-8 text, escape sequences,
`printf` and regular expression corner cases. **The task is solved only if the
source check passes, the build succeeds and every case matches exactly.**
Each case runs with a 10 second time limit.
