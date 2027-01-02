# 0. Introduction

> NZ is still in development and is not stable. Anything in this documentation can change.

**NZ is a small, safe and clear language for tools and native programs. It is a personal study, and experimental.**

The design goal is memory safety through **ownership** and **borrowing**, checked at compile time. The syntax is a plain brace syntax with classes, structs, interfaces, generics and properties. What NZ is for, and what does not grow now, is in the [Design Charter](+/Design-Charter.md#purpose).

**Syntax reference.** This guide is a tour. For a construct-by-construct reference (its syntax and a short example), see [Syntax Reference](+/Syntax-Reference.md).

NZ programs **compile to C and run** through `clang` (`nzc run`), after passing the lexer, parser and semantic analysis. The compiler translates NZ to C; this describes the current implementation. **Ownership and borrow checking are active**: owned objects are freed deterministically, and strings are freed with their last holder (see [Ownership](+/Ownership.md) and [Compiler](+/Compiler.md)).

## 0.1 Installation and Hello World

**Requirements:**

- **The compiler**: `nzc` is built from the project's repository (not public yet).
- **Git**
- **clang**: the C compiler that `nzc` uses to build programs for this machine (set `NZ_CC` to use another one; other targets use `zig cc`, or the compiler in `NZ_TARGET_CC`).
- **TCC** (optional): `--cc tcc` builds a debug build with it (`NZ_TCC`, or `tcc` on the PATH), which compiles faster; by default `clang` builds everything, debug and release builds alike (see [Compiler](+/Compiler.md#build-units-and-the-object-cache)).
- **Code editor**: any. `nzc lsp` is a language server for editors, and the extension `vscode-nz` uses it in VS Code (see [Compiler](+/Compiler.md#editors-nzc-lsp-and-vs-code)).

**Running NZ code with `nzc run`:**

1. Get the code and enter its folder.
2. Run `nzc run <file.nz|folder>`. The compiler checks the program (every error is printed at once with its line and column), translates it to C, builds it with `clang`, and runs it.
3. `nzc check <file.nz|folder>` only checks and prints `ok`; `nzc build <file.nz|folder>` leaves an executable (for a folder, in its `bin` folder). A folder is a package (see [20.1](20-module-system-and-visibility.md#201-packages)).

In the folder of a project (one with a `Package.nz`), leave the path out: `nzc run`, `nzc check`, `nzc test`, `nzc build --release`. Arguments for the program go after `--`: `nzc run -- input.txt`.

```bash
# in the compiler repository (its source is not public yet)
nzc run examples/hello.nz
```

The program in `examples/hello.nz` prints its greeting and exits with code 0:

```text
Halo, NZ
```

The same program, with an English greeting:

```nz output="Hello, NZ\n"
package main;

// main.nz
import std.io.Console;

void Main(string[] args) {
    Console.WriteLine("Hello, NZ");
}
```

Every file of a package starts with a `package` line. In a program made of a folder, the package is named after the folder that holds the file (`package main;` for a folder called `main`); see [20.1](20-module-system-and-visibility.md#201-packages). `import` lines come next, then the declarations.

A single file can be shorter. A file without a `package` line is a **script**, and statements written at its top run as the program's `Main`:

```nz output="Hello, NZ\n"
import std.io.Console;

Console.WriteLine("Hello, NZ");
```

`nzc hello.nz` runs it; the words after the file are the program's arguments, `args` (see [20.1](20-module-system-and-visibility.md#scripts)).

The `examples/` folder holds more programs that run the same way, for example `../examples/fibonacci.nz` and `../examples/shapes.nz`. `../examples/stack.nz` (a stack and a queue) and `../examples/bst.nz` (a binary search tree) build linked structures and free every node they own.

## 0.2 Toolchain

`nzc` is the NZ compiler. The table below is written automatically from the command list inside its code.

<!-- GEN:cli -->
| Command | Purpose |
|---|---|
| `nzc new <folder> [--script]` | Create the folder `folder` (it must not exist, or be empty) with a project named after it: `Package.nz` (`Name`, `Version = "0.1.0"`, `Source = "src"`), `src/main.nz` with a `Main` that prints a line, and `.gitignore` with `/bin/`, the folder `nzc build` writes to. The folder's name must be a package name: a letter or `_`, then letters, digits or `_`. `--script` writes one file `<folder>.nz` instead (the `.nz` is added when missing): a script with the line `#!/usr/bin/env nzc`, marked executable on Linux and macOS. Each file written is named on stdout; nothing that exists is overwritten. |
| `nzc init [folder] [--script]` | Write the files of `nzc new` into an existing folder, the current folder when none is given, with the project named after the folder. A file that exists already is never overwritten: `init` stops before it writes anything, with status 1, and names the file (a `.gitignore` of a repository too; remove it, or add `/bin/` to it by hand after `init` of a copy). `--script` writes `<folder>.nz` in the folder. |
| `nzc check [file.nz\|folder] [--target triple] [--no-runtime] [-I dir] [--verbose] [--offline] [--format human\|json] [-Werror]` | Check a file, or a folder as a package with the packages it imports: types, names, `null` and the other rules; print every error at once. Without a path, `check`, `build`, `run` and `test` take the current folder when it holds a `Package.nz` (`nzc check` is `nzc check .`), and options go without one too (`nzc build --release`); the folders above it are not searched, and without a `Package.nz` the path is needed. A project folder (with a `Package.nz`) first resolves its dependencies (see `nzc fetch`); `--offline` (also for `build`, `run` and `test`) fetches nothing. `--format json` (also for `build`, `run` and `test`) prints one JSON object per diagnostic, one per line, instead of the excerpts (see `docs/+/Compiler.md`); on `check` they go to stdout and nothing else is printed. `--no-runtime` (also for `build` and `run`) checks a program that links the C library only: its entry point is `void Main()` or `int Main()` (the exit status), and strings, `Console`, classes, arrays, `List<T>`, `Abort` and `Assert` are refused; unions, the interfaces of `std.core`, exceptions that are structs of plain data and the system calls of `std.bare` work. `-I dir` (repeatable, also for `build`, `run` and `test`) adds a folder where `import c "header.h";` looks for C headers, after the folder of the importing file; `--verbose` prints, before the report, what each imported C header gave and each declaration that was skipped, with the reason. |
| `nzc build [file.nz\|folder] [-o out] [--target triple] [--all-targets] [--release] [-g] [--leaks] [--sanitize] [--rebuild] [--cc clang\|tcc] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--no-runtime] [--emit-c-part out.h] [--emit-c dir] [--format human\|json] [-Werror]` | Check the program, translate it to C, and compile it to an executable with a C compiler (below): `<folder>/bin/<folder>` for a package, the file's name in the current folder for a file, or `-o`. A debug build by default: no optimisation, debug info (`-g`) and `#line` directives, so a debugger or a sanitizer report shows `.nz` files and lines. `--emit-c-part out.h` writes, instead of an executable, the C of the `[Export]` functions and what they need, all `static inline`, with no `main` and no `#include "nz.h"`: a header to include after the runtime header. `--release` builds optimised C (`-O2`) without debug info; the program behaves the same. `--release -g` (also for `run` and `test`) keeps the debug info and the `#line` directives in the optimised build; `-g` alone changes nothing, as a debug build has them (it does not go with `--emit-c-part`). Each `#line` directive names a `.nz` file by its absolute path (a file of the standard library by `<builtin>/std/...`), so gdb and lldb find it from any folder (see "Debugging" in `docs/+/Compiler.md`). `--target triple` (also for `check`) builds for another machine, with that target's executable suffix, link libraries and defines. The triples, each with its short name, are `x86_64-unknown-linux-gnu` (`linux`), `aarch64-unknown-linux-gnu` (`linux-arm`), `x86_64-unknown-linux-musl` (`linux-musl`) and `aarch64-unknown-linux-musl` (`linux-musl-arm`) (static executables), `x86_64-pc-windows-gnu` (`windows`), `x86_64-pc-windows-msvc` (no short name), `x86_64-apple-darwin` (`macos`), `aarch64-apple-darwin` (`macos-arm`) and `wasm32-wasi` (`wasi`, a `.wasm` module for a WASI runtime). `--target browser` builds wasm32-wasi for a web page: `<name>.wasm`, its loader `<name>.js` (plain JavaScript) and `index.html`, a page that runs the program and shows what it prints (see "Running in a browser" in `docs/+/Compiler.md`); with `--release` it is optimised for size (`-Oz`) and stripped, and with `--release -g` optimised for size and not stripped. `--target linux-bare` (x86_64) and `--target linux-bare-arm` (aarch64) build NZ Bare: a static Linux executable with no C library, whose `_start`, system calls and failure path come with `nzc`; they imply `--no-runtime`, and `run` takes `linux-bare` on an x86_64 Linux machine. This machine's own triple is built with `clang --target=<triple>`; any other with `zig cc -target <triple>`, which brings the target's C library, so no sysroot is needed. `nzc` takes the `zig` in `NZ_ZIG`, else a `zig` next to `nzc`, else the `zig` that built `nzc`, else the first `zig` on the PATH. `x86_64-pc-windows-msvc` builds only on Windows, as `zig cc` cannot link against Microsoft's C libraries. `NZ_CC`, when set, is the C compiler for this machine only; `NZ_TARGET_CC`, when set, names a C compiler to use for the other targets instead of `zig cc`, and it gets `--target=<triple>`. Without `--target` nothing is passed and the build is for this machine. `run` and `test` start the program here, so they refuse a target that does not run on this machine. `--all-targets` builds one executable for every target but `x86_64-pc-windows-msvc`, named `<name>-<short name>` with the target's suffix, into the folder `-o` names (else where `build` writes), prints a table of what built, goes on after a target that fails, and exits with 1 when one did. `--leaks` (also for `run` and `test`) builds the allocation report in: at a normal exit the program prints `nz: live owned objects = N` and `nz: live strings = N` (and `nz: live native blocks = N` when it used native memory) on stderr, as `NZ_ALLOC_REPORT=1` makes any program do; the exit status stays the program's own. `--sanitize` (also for `run` and `test`) builds with the address and undefined-behavior sanitizers, and on Linux the leak sanitizer, with debug info; the first report ends the program with a non-zero status. It is for this machine only (no `--target` of another machine), and goes with `--release`. The C is compiled in units, one for the runtime and one for each source file whose functions it holds (each package with clang), in parallel (`-j n`, else `NZ_JOBS`, else one per processor), and each object is kept in a cache (`NZ_CACHE_DIR`, else `$XDG_CACHE_HOME/nzc`, else `~/.cache/nzc`) under a hash of its C text, the flags, the target, the compiler and the runtime, so a build of an unchanged unit only links; `--rebuild` compiles every unit again. Every build uses clang, or `NZ_CC` when set (`zig cc` for another target, or `NZ_TARGET_CC` when set): a debug build the same compiler as a release build, so a difference between two compilers in undefined behaviour cannot make a program work in one and fail in the other. `--cc tcc` uses TCC instead (`NZ_TCC`, else `tcc` on the PATH; an empty `NZ_TCC` means none), only for a debug build for this machine, and a unit TCC cannot compile is compiled with clang, with a note; `--cc clang` is the default. `--stack-size size` (also for `run` and `test`) gives the stack the program runs on, as bytes or with `K`, `M` or `G` (`256M`), 64K to 1T, instead of `StackSize` in `Package.nz`; without either, a program on Linux or macOS gets the stack limit of the process (`ulimit -s`), else 8M. A deep recursion that runs out of it stops the program with `nz: stack overflow` and status 1 (Linux and macOS). `--emit-c dir` builds as usual and also writes each C file of the program into `dir` (created when missing): the runtime unit as `nz_runtime.c` when the build has one, and each unit under the name its `#line` directives use; it does not go with `--emit-c-part` or `--all-targets`. |
| `nzc run [file.nz\|folder] [--target triple] [--release] [-g] [--leaks] [--sanitize] [--rebuild] [--cc clang\|tcc] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--no-runtime] [--format human\|json] [-Werror] [-- args...]` | Build the program in a temporary location (a debug build, or optimised with `--release`), run it, and exit with its exit code. Everything after `--` is passed to the program as the `string[] args` of `Main`, `nzc run tool.nz -- input.txt "two words" ""` gives three arguments, the first `args[0]` (the program's own path is not in `args`), and a word that looks like an option (`--release`) is the program's too. Options of `nzc` go before the `--`. The first word that is no option is always the path, so the arguments of the project in the current folder also need the `--`: `nzc run -- input.txt` is `nzc run . -- input.txt`, and `nzc run input.txt` looks for a program of that name. `-L dir` (repeatable, also for `build` and `test`) adds a folder where the linker looks for the libraries `[Link]` names. |
| `nzc test [file.nz\|folder] [--filter text] [--list] [--target triple] [--release] [-g] [--leaks] [--sanitize] [--rebuild] [--cc clang\|tcc] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--format human\|json] [-Werror]` | Build the package's `[Test]` functions (a debug build, or optimised with `--release`) and run each in its own process; report each result and leaks. A test that returns normally but leaves owned objects, native blocks or strings alive fails, so the allocation report is always on and `--leaks` changes nothing. With `--sanitize` a sanitizer report fails its test. `--filter text` (repeatable) runs only the tests whose name holds one of the texts, and the report counts only those; when none matches, `nzc: no test matches the filter` goes to stderr and the exit status is 1. `--list` checks the package and prints the name of each test that would run, one per line on stdout, without building anything. |
| `nzc install <file.nz\|folder> [--to dir] [-g] [--rebuild] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--no-runtime] [--format human\|json] [-Werror]` | Build the program as `nzc build --release` does, for this machine, in a temporary folder, then copy the executable into `--to dir`, else `~/.local/bin` (`%USERPROFILE%\.local\bin` on Windows); the folder is created when missing. The executable keeps the name `build` gives it, the file's name or the folder's, and replaces one of that name in one step, so a failed build leaves the old one as it was. Nothing is written outside that folder and no other program is asked for rights. The path written is printed on stdout; when the folder is not on the `PATH`, a note on stderr says so. |
| `nzc clean [folder] [--cache]` | Remove what `nzc build` writes for the package or project in `folder` (the current folder when none is given): the executables in its `bin` folder named after the folder, `<name>` and `<name>-<short name>` with each target's suffix (a file of such a name that is no executable stays), the `.js` loader of a web build and the `index.html` that `nzc` wrote, and then `bin` itself when it is empty. Any other file stays. Each path removed is printed on stdout. `--cache` also removes the object cache, the C header cache and the cache of `zig` in the cache folder (`NZ_CACHE_DIR`, else `$XDG_CACHE_HOME/nzc`, else `~/.cache/nzc`), but not the package store, which `--offline` builds need; it removes nothing when the cache folder holds anything else, and should not run while a build runs. Deleting the whole cache folder is safe too. |
| `nzc fmt [--check] <file.nz\|file.md\|folder>...` | Format NZ code in its one official format, which has no options: 4 spaces of indentation, `{` at the end of the line, one statement per line, at most one blank line in a row, spaces around binary operators, and lines broken at 100 characters where a call, a parameter list, a chain of one operator, a conditional or an initializer allows it (see `docs/+/Compiler.md`). Only the space between tokens changes: tokens and comments stay as written, and the result must parse to the same tree, or nothing is written. Each file, and each `.nz` and `.md` file under a folder, is rewritten in place and its name printed. `--check` writes nothing, lists the files that would change and exits with 1 when there is one. `nzc fmt -` reads standard input and writes the result to standard output, for editors. A file that does not parse is left as it is, with its error, and the exit status is 1. In a Markdown file (`.md`) each fenced block whose info string starts with the word `nz` is formatted, and the rest of the file stays as it is; a block that does not parse, an indented block and an empty one are left as they are, without an error. |
| `nzc docs <dir>` | Refresh the `GEN` sections of the markdown files in a folder. |
| `nzc lsp` | Run the NZ language server over standard input and output, for an editor: the Language Server Protocol, with diagnostics as you type, hover with the type and the doc comment, go to definition, references, document symbols, completion after `.` and of the names in scope, and formatting with `nzc fmt` (see `docs/+/Compiler.md`). An editor starts it; the VS Code extension `vscode-nz` runs `nzc lsp`. Messages about the server go to standard error. |
| `nzc <file.nz> [args...]` | Run a script: `nzc app.nz a b` is `nzc run app.nz -- a b`, a debug build run at once, and every word after the file is the program's, options too. A first word that ends in `.nz` and is not a command is the file. The first line of a script may be `#!/usr/bin/env nzc`, so a file marked executable runs on its own on Linux and macOS. A file without a `package` line is a script, in package `main`; its statements may stand at the top of the file, without `Main` (see `docs/+/Compiler.md`). |
| `nzc add <url\|folder> [--tag t\|--commit c\|--hash h] [-C folder]` | Add a dependency to the `Package.nz` of the project in the current folder (or `-C folder`), under the name the package gives itself in its own `Package.nz`, then fetch as `nzc fetch` does. The source is an archive when it is an `https://` (or `file:///`, or `http://` to this machine) URL ending in `.tar`, `.tar.gz`, `.tgz`, `.tar.xz` or `.tar.zst`: `--hash` gives the BLAKE3 hash of its bytes, else the hash of what was downloaded is written. It is a folder of this machine (`Path`, as written) when it is a folder with a `Package.nz` and neither `--tag` nor `--commit` is given. Else it is a git repository (a URL, or a folder that holds a repository), at `--tag`, at `--commit`, or without either at the commit its default branch names now. `Package.nz` is left as it was when the fetch fails. |
| `nzc remove <name> [-C folder]` | Take the dependency `name` out of `Package.nz` and `Package.lock`. |
| `nzc fetch [-C folder]` | Resolve the dependencies of the project, direct and indirect, into `Package.lock` and the package store (`<cache>/pkg/<content hash>`, the cache folder of `build`): a dependency whose `Package.nz` entry is unchanged keeps what the lock pins (the commit a tag gave, the content hash of its files), a new or changed one is fetched. Git sources are read with `git`, archives over HTTPS; nothing fetched is run. Two packages that ask for the same name must ask for the same source and the same tag, commit or hash, and a cycle is an error. `check`, `build`, `run` and `test` of a project read the lock (and write it when there is none); with `--offline` they fetch nothing, and a package the store lacks is an error. |
| `nzc update [name...] [-C folder]` | Resolve the named dependencies (all when none is named) again, so a tag is read anew, and write `Package.lock`. |
| `nzc tree [-C folder]` | Print the dependency graph `Package.lock` records: the project, then each package under the one that depends on it, with its source and commit. |
| `nzc explain <NZxxxx>` | Print what a diagnostic code means: its title, its help, whether it is a rule or a gap ("not supported yet"), the reason, and, for the codes that have one, a minimal wrong program and the fix. Exit status 1 for a code the compiler does not have. |
| `nzc targets [--format human\|json]` | List every target `--target` takes: its short name, its triple, and whether a program built for it runs on this machine (so `nzc run` and `nzc test` take it). With `--format json`, one JSON object: `{"targets":[{"name":"linux","triple":"x86_64-unknown-linux-gnu","runs_here":true,"web":false,"bare":false},...]}`, with `name` null for a triple without a short name. |
| `nzc env [--format human\|json]` | Show what a build would use on this machine and where each came from: the version, commit and build date of `nzc`, its own path, the runtime folder (from `NZ_RUNTIME`, next to `nzc`, or the source tree `nzc` was built from), the default target (this machine; `--target` picks another), the cache folder (from `NZ_CACHE_DIR`, `XDG_CACHE_HOME` or `HOME`) and the package store, the C compiler for this machine (`NZ_CC`, else `clang` for every build), TCC (used only with `--cc tcc`) and `zig` (from `NZ_ZIG`, next to `nzc`, the `zig` that built `nzc`, or the PATH), each with the path found, the first line of its version and where it came from, or `not found`, and the `NZ_` variables that are set. It changes nothing and exits with 0, also when a tool is missing. With `--format json`, one JSON object with the same fields. |
| `nzc completions <bash\|zsh\|fish\|powershell>` | Print, on stdout, a completion script for the shell named: the commands, the options of each command and the values of `--format`, `--cc`, `--target` and `help`, written from the same table as `nzc help`. Load it from the shell's start file: `source <(nzc completions bash)` in `~/.bashrc`, `source <(nzc completions zsh)` in `~/.zshrc` (after `compinit`), `nzc completions fish | source` in `~/.config/fish/config.fish`, and `nzc completions powershell | Out-String | Invoke-Expression` in the PowerShell profile. |
| `nzc parse <file.nz>` | Parse a `.nz` file and print its AST, or the syntax errors. |
| `nzc help [command]` | Print an overview of the commands and the options used most. `nzc <command> --help` (`-h`, or `nzc -h <command>`) prints the usage of one command, one line of what it does, one line for each of its options and environment variables, and examples. `nzc help <command>` prints the same and then the full description of the command, the text of the `cli` section of `nzc docs`. `nzc -h` and `nzc --help` are `nzc help`; `nzc` with no argument prints the overview on stderr and exits with 2. On a terminal at least 80 columns wide the overview is a panel: the NZ logo, a divider, the version, the host, the C compiler, the runtime folder and the commands; a pipe or a file, a narrower or unknown width, or `NZ_NO_LOGO` or `NO_COLOR` set gives the plain text. |
<!-- /GEN -->

`nzc test` runs the functions marked `[Test]`; see [11.1](11-testing-and-debugging.md#111-unit-testing).

`nzc help` prints the commands with one line each, and `nzc help <command>` (or `nzc <command> --help`) the options, environment variables and examples of one command; see [Help on the command line](+/Compiler.md#help-on-the-command-line).

**Debug and release builds.** `build`, `run` and `test` make a debug build unless `--release` is given. A debug build compiles the C without optimisation and with debug info (`-g`), and the C carries `#line` directives that name the `.nz` file and line of every statement, so gdb, lldb and sanitizer reports show NZ source: `break main.nz:12` stops on line 12 of `main.nz`. A release build compiles the C with `-O2` (and `-fwrapv -fno-strict-aliasing -ffp-contract=off`, so the optimiser keeps every behaviour of the debug build) and without debug info: it runs faster and prints exactly what the debug build prints. `--release` is accepted by `build`, `run` and `test`.

**Warnings.** A warning is a problem that does not stop the build. It prints as `warning[NZxxxx]:` and its message, with the place and the source line below, in the form of an error. After all the diagnostics of a run comes one summary line that names the path as you typed it, such as `main.nz: 1 warning(s)` or `main.nz: 1 error(s), 2 warning(s)`. `check` still ends with `ok` and exit code 0 when there are only warnings. The warnings are: a `package` line that differs from its folder; an import of the package of the same file (see [20.1](20-module-system-and-visibility.md#201-packages)); a `///` documentation comment that is not attached to a declaration (see **Comments** below); and an attribute name the compiler does not know (see [24.1](24-reflection-and-meta-programming.md#241-attributes)). The last one:

```nz warning="unknown attribute"
package main;

[Cache(60)]
int Add() {
    return 1;
}

void Main(string[] args) { }
```

The exit code of `nzc run` is the one of the program, and 130 when Ctrl+C ended it. Otherwise the exit code of `nzc` is 0 on success, 1 when the program has errors (or when `-Werror` turned a warning into one), and 2 when the command line itself is wrong (a missing or unknown command or option). When a file has a syntax error, or the loader cannot find a package or a file, `check` prints the errors and the summary line, while `build` and `run` print the errors only, with no summary line, and stop before checking. When the loader cannot read anything at all (a path that does not exist, a folder with no `.nz` files) the message is `nzc: <message>` with exit code 1 and no summary. `-Werror` is accepted by `check`, `build`, `run` and `test`, not by `parse` or `docs`: it prints the same warnings, ends with `1 warning(s) treated as errors`, and exits with 1.

## 0.3 Characteristics, Rules and Naming

> ⚠️ Note: NZ is **case-sensitive**. Access is set with `public` and `private`, and the case of a name follows its kind: types, functions, methods and properties start with an uppercase letter, fields, locals and parameters with a lowercase one (see [20.3](20-module-system-and-visibility.md#203-access-modifiers)).

**File naming**

- **Do**:
  - `main.nz`
  - `counter.nz`
  - `http_client.nz`, with its tests in `http_client_test.nz`
- **Avoid**:
  - `Main.NZ` (the extension is always `.nz`, lowercase, written in full)

**Characteristics of NZ:**

- **File extension**: `.nz`.
- **Statically typed**: all types are checked at compile time.
- **Type inference**: `var` infers the type from the initial value.
- **Ownership**: memory is managed through ownership and borrowing and freed at known points; `Arc<T>` is the explicit choice for shared data (see [Memory Model](+/Memory-Model.md)).
- **Null safety**: `null` is only allowed for optional types `T?`, and a `T?` must be checked before it is used.
- **Familiar syntax**, with three rules of its own:
  1. `package a.b;` at the top of every file and `import a.b.C;` replace `namespace`. A folder is a package, and `import` brings in one name, an alias, a group or a whole package (see [20.1](20-module-system-and-visibility.md#201-packages)).
  2. The opening brace `{` stays on the same line.
  3. Access is written with a keyword: a member without `public` is private to its type, and a top-level declaration without `public` is seen only in its package. The first letter of a name follows its kind and sets no access.

**Comments**:

```nz fragment
// a single-line comment
int x = 5; // explains the value of x

/*
a comment
over several lines
*/
```

A run of `///` lines directly before a declaration is its **documentation comment**, written in markdown. It belongs to the top-level item, the member (field, property, method) or the enum variant that follows, written before the modifiers (`/// x` then `public class C`). `////` and more slashes make a plain comment, and so do `//` and `/* */`. A plain comment between the run and the declaration does not detach it; a blank line does. The stored text is each line without `///` and one following space.

A run that does not belong to any declaration gives a warning: a blank line after it, a place inside a body or before a statement, the position before the `package` line or an `import`, the end of a file, or after code on the same line (`int F() { } /// x`). Under `-Werror` the warning fails the build.

```nz warning="not attached"
package main;
/// lost

int F() {
    return 1;
}

void Main(string[] args) {
}
```

```nz output="2\n"
package main;
import std.io.Console;
/// Adds one.
int Inc(int x) { return x + 1; }
void Main(string[] args) { Console.WriteLine($"{Inc(1)}"); }
```

Parameters and statements have no documentation comments. A `///` inside a string, a raw string or an interpolation hole is not a documentation comment (inside a hole `//` starts an ordinary comment of the hole's own lexing).

**Keywords**

<!-- GEN:keywords -->
NZ has 64 keywords: `import` `package` `void` `public` `private` `class` `struct` `enum` `interface` `var` `new` `this` `if` `else` `while` `for` `foreach` `in` `break` `continue` `return` `switch` `case` `default` `is` `ref` `using` `defer` `unsafe` `true` `false` `null` `abstract` `base` `const` `do` `nameof` `operator` `override` `params` `protected` `readonly` `mut` `sealed` `sizeof` `static` `type` `union` `virtual` `where` `async` `await` `move` `lock` `yield` `extern` `volatile` `fixed` `stackalloc` `try` `catch` `finally` `throw` `derive`.
<!-- /GEN -->

[Contents](README.md) · Next: [1. Basic](01-basic.md#1-basic)
