# Compiler

`nzc` is the NZ compiler: one command that checks a program, translates it to C and compiles that C to an executable. The commands and their options are listed in [0.2 Toolchain](../00-introduction.md#02-toolchain), and `nzc help` prints them (see "Help on the command line"); this page describes how a run goes and what a tool can rely on.

## Stages

| Stage | Content |
|---|---|
| 1 | Lexer and parser: NZ syntax, `package`, `import`, access keywords and the case of names |
| 2 | Semantic analysis: symbols, types, imports, `null` and `T?` |
| 3 | Ownership and borrow checking: owned objects are freed when they leave scope, strings with their last holder |
| 4 | Code generation: the program as C, which includes the runtime header `nz.h` |
| 5 | The C compiler: `clang`, or the compiler named by `NZ_CC`, for a debug and a release build alike; `zig cc`, or the compiler named by `NZ_TARGET_CC`, for another target; or TCC with `--cc tcc` (see "Build units and the object cache") |

`nzc check` runs stages 1 to 3; `build`, `run` and `test` run all five.

## Packages and the loader

One folder is one package. `nzc check|build|run` accept a file or a folder:

1. **A folder** is the entry package. Its name is the folder name; when the `package` line has dots and the folder path ends with that name (`src/app/cli` with `package app.cli;`), the name is that dotted name. The folder name must be an ASCII identifier, not a reserved word, without dots, and its first segment must not be `std`.
2. **A file** is an entry package on its own. Its name is taken from the `package` line; a file without one is a script, in the package `main`. Other files in its folder are not read, unless the program imports the package of the file itself (`package app;` in `app/main.nz` with `import app.Helper;`): that import reads all the other `.nz` files in the folder as part of the package, so a broken sibling file fails the build. When a name is missing and another file of the folder declares it, the help of the error names that file and, where the folder can be built, the command: ``help: `Lexer` is declared in `lexer.nz`: build the folder, `nzc build .` ``. Inside a project the command names the project folder.
3. **The source root**: the folder above the entry folder, or the path before the dotted name; for a script, its own folder. `import a.b.C;` loads the folder `<root>/a/b`. The `std` package and built-in packages are not loaded from a folder.
4. Packages are loaded breadth-first: the entry package first, then the imported packages in import order; the files of one package are read in file name order (Unicode string order). A package that was already seen is not loaded again, so a cycle does not make the loader spin; the checker reports cycles, one error per group of packages that import each other.
5. A `package` line that differs from the package name becomes a warning in folder mode, and also in imported packages in file mode; the name from the folder is used.
6. **Scripts.** A file without a `package` line belongs to no package: the loader leaves it out of its folder's package, and a folder with scripts only is an error. `nzc app.nz args...` runs a script (or any file) as `nzc run app.nz -- args...` does. The lexer skips a first line that starts with `#!`, also after a byte order mark. A script whose first word is at most two edits away from `package` and is followed by a name and `;` gets a warning.
7. **A project** is a folder with `Package.nz` at its root. The loader parses the manifest without checking it, refuses any other form than one constant object initializer of `PackageManifest`, and then takes the entry package `main` from the files of the `Source` folder and the imports from that folder. A `package main` file at the root, when `Source` names another folder, is an error. `nzc check` prints the name, version, source folder and dependencies before `ok`; nothing fetches the dependencies.

A file that fails to parse is still shown with its errors, but contributes no declarations. A message can point into several files: its related labels name the file of each place.

**Names.** Every top-level declaration has a qualified path (`geo.Point`). A file may use the short names of its own package (all its files), of its explicit imports and aliases, and then of its globs (the lowest rank; two globs that bring one name are ambiguous only where the name is used). Two packages may declare the same name.

The entry point is `<entry package>.Main`: a folder without `Main` is an error for `check`, `build` and `run`. Top-level statements are parsed into an implicit `Main` of their package: it takes `string[] args` when the statements name `args`, and returns `int` when a statement returns a value (then `return 0;` ends it). The loader checks that one file of the entry package at most has them and that no written `Main` stands beside them.

Warnings are a channel separate from errors. A warning is printed as `warning[NZxxxx]:` and its message in the form of an error, followed by one summary line per call that names the path as the user typed it; a warning does not change the exit code, and becomes an error only with `-Werror` (for `check`, `build`, `run` and `test`). The exit codes of `nzc`: 0 success, 1 there are errors, 2 wrong command. The warnings so far: a `package` line that differs from the folder; an `import` of a package from the file itself; a `///` documentation comment that is not attached to a declaration; and an unknown attribute name. After a syntax error or a loader error, `check` prints the errors and a summary line, while `build` and `run` print the errors only, with no summary line; when the loader reads no file at all, the message is `nzc: <message>` with no summary.

## Limits

- The parser stops at 1000 levels of parentheses, and at 1000 levels of prefix operators and casts ("expression nested too deeply").
- The checker stops at 1200 levels of nested code ("code is nested too deeply to check").
- `build` and `run` refuse an expression whose C would nest too deeply for the C compiler ("expression nested too deeply to compile"), even though `check` passes; split it with local variables.

## `nzc test`

`nzc test` checks the package in test mode (the same check, without the rule that a `Main` must exist), builds the functions marked `[Test]` of the entry package, and runs each test in its own process, so a failed `Assert` or an `Abort`, which end the process, end only their own test. A test passes when its process exits with code 0 and leaves no owned object, native block or computed string alive (the process runs with `NZ_ALLOC_REPORT=1`, and the runtime's report is read). An ordinary build (`build`, `run`) leaves out the tests and the top-level functions that only tests reach.

The report goes to stdout; the exit code is 0 when every test passes, and 1 when one fails or there are errors. A package with no test prints `nzc: no tests found` on stderr and exits with 0. The temporary folder of the build is deleted when `nzc test` finishes, also on failure.

`nzc test --leaks` is accepted and changes nothing, since the report is always read; `nzc test --sanitize` builds the tests with the sanitizers (below), and a sanitizer report fails its test.

`nzc test --filter <text>` runs only the tests whose name holds the text (the option may be given more than once, and a test runs when its name holds one of the texts); the report counts only those. When no test matches, `nzc: no test matches the filter` goes to stderr and the exit code is 1, so a misspelled filter does not pass unnoticed. `nzc test --list` checks the package and prints the name of each test that would run, one per line, without building anything.

Limits: no time limit per test (a test that does not stop hangs `nzc test`), no parallel test runs, and the temporary folder is left behind when `nzc` is killed.

## `nzc fmt`

`nzc fmt` writes NZ code in its one official format. The format has no options: all NZ code formatted with it looks the same.

```text
nzc fmt app.nz src/      rewrite each file in place, and each .nz and .md file under a folder; print the names of the files it changed
nzc fmt --check src/     write nothing; list the files that would change, and exit with 1 when there is one
nzc fmt -                read standard input and write the result to standard output (for editors)
nzc fmt guide.md         format the fenced nz blocks of a Markdown file; the rest of the file stays as it is
```

The format in short:

- 4 spaces of indentation per level. `{` at the end of the line of what it opens; `} else {`, `} catch`, `} finally` and `} while (...);` on one line.
- One statement per line. A block that holds one statement may stay on one line (`{ return x; }`, `{ get; set; }`, `{ }`); a block that holds two or more statements or members, or that the file wrote over several lines, is written over several lines.
- `case` and `default` one level inside the braces of a `switch`, and the statements of a section one level deeper. The label of a loop stays on the loop's line (`outer: for (...)`).
- One space on each side of a binary operator, an assignment, `=>` and the `?` and `:` of a conditional; none after a prefix operator (`-x`, `!ok`) or before a postfix one (`i++`, `x?`), none inside `( )` and `[ ]`, one after a comma.
- Blank lines are kept, at most one in a row, and never right after `{` or right before `}`. Other line breaks inside a statement stay where the file had them; a continued line is indented one level more than the line its statement started on.
- A line longer than 100 characters is broken: before each operator of a chain of one operator (`a && b && c`) or of a conditional (`c ? a : b`), or inside the brackets of a call, a parameter list, a collection or an initializer, one element per line, the closing bracket on a line of its own. A line with no such place stays long.
- Comments stay where they are: a comment after code stays after it, with the spaces before it, so a column of comments stays a column; a comment on a line of its own stays on its own line, indented like the code that follows it. Literals are kept byte for byte, so the text of a string (verbatim, raw or interpolated) never changes, and so is a `#!` first line.

`nzc fmt` changes only the space between tokens. Before it writes a file, it parses the result again; when that does not give the same tokens and the same syntax tree, it writes nothing and reports an internal error. A file that does not parse is left as it is, its error is printed, and the exit status is 1.

A Markdown file (`.md`) is formatted when it is named on the command line or lies under a folder named there. Each fenced block whose info string starts with the word `nz` is formatted as a file of its own, and its info string (`output=`, `error=` and the rest) and the text around it stay as they are. A block that does not parse, as a block that shows an error on purpose often does, is left as it is without an error, and so are a block whose fence is indented and an empty block. The `nz` blocks of this guide are kept formatted: from the root of the guide, `nzc fmt --check README.md TRADEMARKS.md docs` lists nothing. Each block also gives what its info string says: `tools/blockcheck.py <nzc> docs <work-folder>` checks or runs every block and prints `passed N of M`.

## Editors: `nzc lsp` and VS Code

`nzc lsp` is the NZ language server. An editor starts it and talks to it over standard input and output with the Language Server Protocol (JSON-RPC messages, each after a `Content-Length` header); messages about the server itself go to standard error. It answers from the compiler's own API, so the editor sees the same errors as `nzc check`:

- **Diagnostics**: the errors and warnings of the document's program, with their codes and related places, when a document is opened, 150 ms after the last change, and at once when it is saved.
- **Hover**: the signature of the name under the cursor and its `///` doc comment, or the type of the expression there.
- **Go to definition** and **find references** (the uses inside the document's program).
- **Document symbols**: the outline of the file, members and enum cases inside their type.
- **Completion**: after `.` the members of the receiver's type, elsewhere the names in scope, the keywords and the built-in type names.
- **Formatting**: Format Document gives the text of `nzc fmt`; a file that does not parse is left as it is.
- **Rename**: renames the name under the cursor at its declaration and at every use the document's program sees, in all its files. A keyword, a built-in type name and a name of the standard library cannot be renamed, and the editor says why before asking for the new name; the new name must be one a declaration can have. A type's constructors are renamed with it; the methods that implement a renamed interface member are not, and other open programs that import the package are not changed.
- **Workspace symbols**: the declarations of every open program whose name holds the characters typed, in order, in any case.

The compiler's own members (their names start with `0`, which no program can write) are never shown, and an event shows its delegate: `event Action<int> Button.Clicked`.

A document's program is its folder, checked as a package (no `Main` needed), as `nzc check <folder>` reads it. A document is checked on its own when it is a script (no `package` line), when it is not saved to a file yet, or when two or more files of its folder declare `Main`, as in a folder of examples. Unsaved changes are read from the editor, the rest of the program from the disk.

In a project, a document is read as `nzc check <project>` reads it. The server looks for a `Package.nz` in the document's folder and the folders above it, up to the folder the editor opened. The source folder that `Source` names is the package `main`, and a folder below it is that package of the project, so `import todo.Todo;` in `src/main.nz` reads `src/todo`. The dependencies are those `Package.lock` pins, read from the package store; the editor fetches nothing and writes no `Package.lock`, so a dependency the store lacks is reported with a hint to run `nzc fetch`. The errors of `Package.nz` itself are shown in that file, and an edit of it, saved or not, is read at once. `import c` looks in the `CInclude` folders, as for `nzc check`.

Positions are counted in UTF-16 units, as the protocol asks, and paths are handled in their POSIX form: Windows paths are not supported yet.

The VS Code extension `vscode-nz` starts the server as `nzc lsp`, with the `nzc` of the setting `nz.compilerPath` (default `nzc`, looked up on the `PATH`). `nz.server.enabled` turns it off, `nz.trace.server` traces the messages, and **NZ: Restart Language Server** restarts it. In Restricted Mode it does not start, and `nz.compilerPath` is read only from the user's settings. The syntax colors, snippets and the Run, Check and Build commands work without the server.

## Help on the command line

`nzc help` (or `nzc -h`, `nzc --help`) prints what `nzc` is, every command with one line, and the options used most. On a terminal at least 80 columns wide it prints a panel instead: the NZ logo on the left, a divider, and on the right the version, the host, the C compiler, the runtime folder and the usage line; below them every command with one line. A pipe or a file, a narrower or unknown width, or `NZ_NO_LOGO` or `NO_COLOR` set gives the plain text, so a tool that reads the help always gets the same bytes. The divider is `|` when the locale is not UTF-8. `nzc <command> --help` (`-h`) prints the short help of that command: its usage, one line of what it does, each of its options in one line, the environment variables it reads, and examples. `nzc help <command>` prints the same and then the full description of the command, the text of its entry in "Commands" below:

```text
$ nzc fmt --help
usage: nzc fmt [--check] <file.nz|file.md|folder>...

Format NZ code in place, in its one format.

Options:
  --check  Write nothing; list the files that would change and exit with 1 when there is one.
  -        Read standard input and write the result to standard output, for editors.

Environment:
  NZ_DIAG_JSON  When set, print diagnostics as JSON lines, as `--format json` does.

Examples:
  nzc fmt src
  nzc fmt --check README.md src

Run `nzc help fmt` for the full description.
```

`-h` and `--help` count anywhere after the command up to a `--`, but as the value of an option (`-o --help`); after `--`, and after the file of a script (`nzc app.nz --help`), they are the program's. The help goes to stdout and exits with 0. `nzc` with no argument prints the overview on stderr and exits with 2, as a wrong command line does.

A mistyped command or option gets the closest one the command takes, and the line after the usage says where to read more:

```text
$ nzc build app.nz --relase
nzc: unknown option `--relase`; did you mean `--release`?
usage: nzc <new|init|check|build|run|test|install|clean|fmt|docs|lsp|add|remove|fetch|update|tree|explain|targets|env|completions|parse|help> <argument>
run `nzc help build` for the options of `build`
```

The help, the usage line, the suggestions, the shell completions, the `cli` table of [0.2 Toolchain](../00-introduction.md#02-toolchain) and the command reference below are written from one table inside the compiler, and its tests check that table against the options the command line takes.

## A project from start to end

```text
nzc new hello             create hello/ with Package.nz, src/main.nz and .gitignore
nzc run hello             build in a temporary folder and run
nzc test hello            run the [Test] functions
nzc build hello           write hello/bin/hello
nzc install hello         build with --release and copy the program into ~/.local/bin
nzc clean hello           remove what build wrote in hello/bin
```

Inside `hello/` the folder may be left out of `run`, `test`, `build` and `check`.

**`nzc new <folder>`** creates the folder (it must not exist, or be empty) with a project named after it: `Package.nz` with `Name`, `Version = "0.1.0"` and `Source = "src"`, a `src/main.nz` whose `Main` prints a greeting, and a `.gitignore` that leaves out `bin/`, the folder `nzc build` writes to (`Package.lock` is kept). The folder's name must be a package name: a letter or `_`, then letters, digits or `_`. **`nzc init [folder]`** writes the same files into a folder that exists, the current one by default. Neither writes over a file: when one of the files exists, or a `src/Program.nz` as versions up to 0.0.120 wrote it, `init` stops before it writes anything and names it. The name `main.nz` is a convention: the file with `package main;` may have any name. With `--script`, both write one script `<name>.nz` instead, which starts with `#!/usr/bin/env nzc` and is marked executable on Linux and macOS. The files of a new project are in the format of `nzc fmt`.

**`nzc install <file.nz|folder>`** builds the program as `nzc build --release` does, for this machine, in a temporary folder, and copies the executable into `--to <folder>`, else `~/.local/bin` (`%USERPROFILE%\.local\bin` on Windows), creating the folder when it is missing. A program of that name there is replaced in one step, so a failed build leaves it as it was. `nzc` writes nothing outside that folder and asks for no other rights. It prints `installed <path>`, and a note on stderr when the folder is not on the `PATH`.

**`nzc clean [folder]`** removes from `<folder>/bin` the executables `nzc build` names after the folder (`<name>`, and `<name>-<short name>` from `--all-targets`, with each target's suffix), the loader and the page of a `--target browser` build when `nzc` wrote them, and then `bin` itself when it is empty; any other file stays. Each path removed is printed. `nzc clean --cache` also removes the object cache, the C header cache and the cache of `zig` in the cache folder (see "Build units and the object cache"), but keeps the package store, which `--offline` builds read.

**`nzc build --emit-c <folder>`** builds as usual and also writes the C files of the program into the folder: the runtime unit as `nz_runtime.c` when the build is in units, and each unit under the name its `#line` directives use, to read or to debug the generated C.

## Tools and machine

**`nzc env`** shows what a build would use and where each came from: the version, commit and build date of `nzc` and its own path; the runtime folder (from `NZ_RUNTIME`, next to `nzc`, or the source tree `nzc` was built from); the default target (this machine, unless `--target` names another); the cache folder (from `NZ_CACHE_DIR`, `XDG_CACHE_HOME` or `HOME`) and the package store; the C compiler (`NZ_CC`, else `clang` for every build), TCC (used only with `--cc tcc`) and `zig` (from `NZ_ZIG`, next to `nzc`, the `zig` that built `nzc`, or the PATH), each with the path found and the first line of its version, or `not found`; and the `NZ_` variables that are set. It changes nothing and exits with 0:

```text
$ nzc env
nzc            0.0.105 (96f0250dca93 2026-12-23)
path           /home/u/.local/bin/nzc
host           x86_64-linux
runtime        /home/u/.local/bin/runtime  (from next to nzc)
target         x86_64-linux  (this machine; --target picks another)
cache          /home/u/.cache/nzc  (from HOME)
package store  /home/u/.cache/nzc/pkg
C compiler     /usr/bin/clang (Debian clang version 19.1.7 (3+b1))  (from the default for every build; `zig cc` for another target)
TCC            not found  (looked in: PATH; used only with --cc tcc)
zig            /home/u/.local/zig/zig (0.17.1)  (from PATH)
```
 **`nzc targets`** lists the targets `--target` takes, with their short names, triples and whether a program built for them runs on this machine. Both take `--format json` for one JSON object.

**`nzc completions <bash|zsh|fish|powershell>`** prints a completion script for the shell: the commands, the options of each command, the values of `--format`, `--cc` and `--target`, and the commands after `help`. Load it from the shell's start file:

```text
source <(nzc completions bash)                          in ~/.bashrc
source <(nzc completions zsh)                           in ~/.zshrc, after compinit
nzc completions fish | source                           in ~/.config/fish/config.fish
nzc completions powershell | Out-String | Invoke-Expression   in the PowerShell profile
```

## Version and target

`nzc --version` (or `-V`) prints `nzc <version> (<commit hash> <build date>)` and exits 0. The hash and the date are the commit `nzc` was built from and the date of that commit, read from git when `nzc` is built from a checkout (or given to `zig build` as `-Dgit-hash` and `-Dbuild-date`), and `unknown` when neither is known. While NZ is in development the version is a development version `0.0.x-dev`, marked on the main branch without a git tag; the versions and what each contains are listed in the compiler's `CHANGELOG.md`. There is no release pipeline.

`nzc build` and `nzc check` take `--target <triple>`; the triples it accepts are listed with the commands in [0.2 Toolchain](../00-introduction.md#02-toolchain), and any other triple is an error. Each triple but `x86_64-pc-windows-msvc` also has a short name, which means exactly that triple:

| Short name | Triple |
|---|---|
| `linux` | `x86_64-unknown-linux-gnu` |
| `linux-arm` | `aarch64-unknown-linux-gnu` |
| `linux-musl` | `x86_64-unknown-linux-musl` |
| `linux-musl-arm` | `aarch64-unknown-linux-musl` |
| `windows` | `x86_64-pc-windows-gnu` |
| `macos` | `x86_64-apple-darwin` |
| `macos-arm` | `aarch64-apple-darwin` |
| `wasi` | `wasm32-wasi` |

Without `--target` the build is for this machine and nothing is passed to the C compiler. This machine's own triple is built with `clang --target=<triple>`; any other triple is built with `zig cc`, which brings the system library of each target, so no sysroot is needed. `nzc` takes the `zig` named by `NZ_ZIG`, else a `zig` next to `nzc`, else the `zig` that built `nzc`, else the first `zig` on the PATH; with none it stops with a message that names these. `NZ_CC` names the C compiler for this machine only. `NZ_TARGET_CC`, when set, is used for every other target instead of `zig cc` and gets `--target=<triple>`; it must find the headers and the C library of the target itself.

`wasm32-wasi` builds a WebAssembly module (`nzc build --target wasi app.nz` writes `app.wasm`) with `zig cc -target wasm32-wasi`, for a WASI (preview 1) runtime. WASI has no `dup`, so `Directory.Delete(dir, true)` fails with `NotSupportedException` there.

`nzc build --all-targets <file|folder>` checks the program once and builds it for every target that has a short name, so every target but `x86_64-pc-windows-msvc`, which needs the Windows SDK. Each executable is named `<name>-<short name>` with the target's suffix (`app-linux`, `app-windows.exe`, `app-wasi.wasm`) and goes into the folder `-o` names, else where `build` writes (the current folder for a file, `<folder>/bin` for a package). It prints a table of the targets with their files and `built` or `failed`, then `built N of M targets`; a target that fails prints its message on stderr, starting with its short name, and the others still build. The exit status is 1 when a target failed.

`nzc run` and `nzc test` start the program on this machine, so they refuse a target that does not run here; a musl target of this machine's processor family runs here, so they accept it.

## Running in a browser

`nzc build --target browser app.nz` builds the program for a web page. It writes three files next to each other: `app.wasm`, the WebAssembly module (wasm32-wasi); `app.js`, its loader, plain JavaScript with no dependencies; and `index.html`, a page that runs the program and shows what it prints. Serve the folder with any static file server and open the page; a page opened straight from a file cannot fetch the module. Nothing runs on the server: the program runs in the page. `nzc build --target browser --release` optimises for size (`-Oz`) and leaves out the debug information, so a hello world is 6 303 bytes (2 727 compressed with gzip) and its loader 15 712; a debug build keeps the debug information and is about 1.7 MB. `nzc check --target browser` checks as for `wasi`. `run`, `test`, `--all-targets` and `--no-runtime` do not take it.

`index.html` is written again at each build as long as its first comment line, which says that `nzc` wrote it, is there; remove that line to keep a page of your own. The loader is written again in the same way; a file of the loader's name that `nzc` did not write stops the build with a message.

**The loader.** `app.js` is a module that exports `load(options)`, `start(options)` and `NzExit`:

```js
import { start } from './app.js';

const program = await start({
    args: ['one', 'two'],                     // the string[] args of Main
    env: { MODE: 'web' },                     // Environment.GetEnvironmentVariable
    stdin: 'a line\n',                        // what Console.ReadLine reads; none by default
    stdout: (text) => output.append(text),    // each piece of text the program writes
    stderr: (text) => errors.append(text),    // default for both: the console, by line
    imports: (program) => ({ env: { twice: (n) => n * 2 } }),
});
program.status;               // the exit status of Main
program.exports.add(2, 3);    // an [Export] function
```

`load` instantiates the module and does not run `Main`; `program.run()` runs it once and returns the exit status; `start` does both. The program stays loaded after `Main` returns, so a page calls its `[Export]` functions afterwards, as `program.exports.<name>(...)`. A call before `Main` ran is refused: `Main` sets up the program (its statics). The statics stay after `Main` returns, so an export reads what `Main` stored; for the same reason a page prints no allocation report, and `--leaks` prints nothing there. The `wasm` option gives the module as a URL, a `Response`, bytes or a compiled module; without it the loader fetches the `.wasm` file next to itself.

The loader gives the module the WASI calls it uses, itself: the standard streams, the clocks, random bytes (`crypto.getRandomValues`), the arguments, the environment and the exit. There is no file system: every file and folder call fails as a missing file does, and `Console.ReadLine()` returns null unless `stdin` was given. Output goes to `stdout` and `stderr` as the program writes it (standard output by line, and all of it when `Main` or an exported call returns).

**Exit and failure.** When `Main` returns, `program.status` is its result (0 for `void Main`). An exception no one catches, a failed check (an integer overflow) or `Environment.Exit` end the program as they end a native one: the message goes to `stderr`, `program.exited` becomes true and `program.status` holds the status (1 for an uncaught exception). In `Main`, `run()` returns that status; in an exported call, the call throws `NzExit`, whose `status` is the status. A trap of the module, or an exception thrown by a JavaScript import, also ends the program, with status 134: in `Main`, `run()` writes `nz: the program stopped:` and the message to `stderr`; an exported call throws the error it was. After the program ended, every call is refused. The `stdout` and `stderr` functions cannot call an export: the program is in the middle of a write.

**Numbers in and out.** `[Export("name")]` functions take and return numbers, `bool` and pointers, as for any export. A JavaScript number goes to `int`, `uint`, `float`, `double` and the narrower types; `long` and `ulong` are `BigInt`. A pointer is a number: an offset into the module's memory, `program.memory`.

**Strings in and out.** A string crosses as UTF-8 bytes in the module's memory:

- the module exports `nz_alloc(size)` and `nz_free(pointer)`, which are `NativeMemory.Alloc` and `NativeMemory.Free`; `program.alloc(size)` and `program.free(pointer)` call them;
- **in**: `program.allocString(text)` copies the text into a new block and gives `{ pointer, length }`; pass both to an export that takes `byte* text, int length`, and free the block after the call (the program copies what it keeps);
- **out**: an export returns a `byte*` to a block from `NativeMemory.Alloc` that holds the byte count as a 32-bit little-endian integer, then the bytes; `program.takeString(pointer)` reads the text and frees the block (a null pointer gives null);
- `program.readString(pointer, length)` reads text the program keeps, for a JavaScript import that takes a `byte*` and a length.

```nz
package main;

import std.io.Console;
import std.interop.*;
import std.text.Encoding;

unsafe string FromHost(byte* text, int length) {
    mut byte[] bytes = new byte[length];
    for (int i = 0; i < length; i++) {
        bytes[i] = text[i];
    }
    return Encoding.UTF8.GetString(bytes);
}

unsafe byte* ToHost(string text) {
    byte[] bytes = Encoding.UTF8.GetBytes(text);
    byte* block = (byte*)NativeMemory.Alloc((nuint)(bytes.Length + 4));
    *(int*)block = bytes.Length;
    for (int i = 0; i < bytes.Length; i++) {
        block[i + 4] = bytes[i];
    }
    return block;
}

[Export("greet")]
unsafe byte* Greet(byte* name, int length) {
    return ToHost($"Hello, {FromHost(name, length)}!");
}

void Main() {
    Console.WriteLine("ready");
}
```

```js
const name = program.allocString('web');
const greeting = program.takeString(program.exports.greet(name.pointer, name.length));
program.free(name.pointer);   // "Hello, web!"
```

**JavaScript functions NZ calls.** `[Import("module", "name")]` on an `extern` function makes it an import of the module, from `std.interop` (`import std.interop.Import;` or `import std.interop.*;`). The loader takes the functions in `imports`, as `{ module: { name: function } }`, or as a function of the program that returns them, so an import can read the program's memory:

```nz
package main;

import std.interop.*;

[Import("env", "twice")]
extern int Twice(int value);

[Import("env", "show")]
unsafe extern void Show(byte* text, int length);

[Export("twice_plus_one")]
unsafe int TwicePlusOne(int value) {
    return Twice(value) + 1;
}

void Main() {
}
```

```js
imports: (program) => ({
    env: {
        twice: (value) => value * 2,
        show: (pointer, length) => console.log(program.readString(pointer, length)),
    },
}),
```

The name may be left out, `[Import("env")]`, and is then the function's own name. Both are names of letters, digits and `_`, not starting with a digit. An import is an `extern` function, so it has no body, is called in an `unsafe` context, takes the types an `[Export]` takes, and is not generic; it cannot also be `[Link]` or `[Export]`. A module whose imports were not all given still loads; calling a missing one ends the program. A program with an `[Import]` builds only for WebAssembly: a build for another target stops with a message that names the function. With `--target wasi` it builds for a WASI host that gives the imports itself.

## Build units and the object cache

`build`, `run` and `test` compile the C in units, not as one file:

- **the runtime unit**: the larger functions of the runtime and the state it keeps, compiled once for each target and set of flags and then taken from the cache. A program unit sees only their declarations, so it does not compile them again. The small functions (checked arithmetic, reference counts, the list macros) stay inline in every unit.
- **the program's units**: with TCC one unit per source file whose functions the program holds, with clang one per package (each clang unit reads the shared declarations again, which costs more than TCC's whole compile), and a main unit for the rest (drop glue, class and interface tables, the statics, the C `main`). A program whose functions all come from one file (with TCC) or one package (with clang) is one unit. A release build (`--release`, with or without `-g`) for this machine is one unit too, so an edit compiles the whole program again. That unit holds only what the program reaches, and the linker leaves out the parts of the runtime that are not used. A program built with `--no-runtime` is one C file with its runtime in it, as before.

The units compile in parallel: `-j n` compiles `n` at once (1 to 64), else `NZ_JOBS`, else one per processor. Each object is kept in a cache under a hash of everything that decides its bytes: the unit's C text, the C compiler (its path, size, modification time and inode), every compiler argument, the target, the files of the runtime folder and the version of `nzc`. A unit that did not change is not compiled again, so a second build of an unchanged program only links, and an edit of one file compiles that file's unit (with clang, its package's unit). The first build after the cache is emptied, or with new flags, also compiles the runtime unit: about half a second with `clang -O0`, two to three seconds at `-O2`, a few tens of milliseconds with TCC. An object is written under a name of its own and then renamed into place, so a reader never sees half an object, and when two builds compile the same unit at once, the last one in place is a whole object of the same C.

The cache is the folder `NZ_CACHE_DIR` when set, else `$XDG_CACHE_HOME/nzc`, else `~/.cache/nzc` (on Windows `%LOCALAPPDATA%\nzc`); without any of them a build compiles in a temporary folder and keeps nothing. Deleting the folder is always safe. The system's C headers are not part of the hash: after a system upgrade, `--rebuild` compiles every unit again (and stores the new objects). Nothing is ever removed from the cache by `nzc`; delete the folder to reclaim the space.

**The TLS client.** A program that has `TlsClient` (every program with `std.net.http`, whose client speaks `https://`) links one more object: the TLS client of the Zig standard library, which `nzc` compiles from the runtime folder with `zig build-obj` for the target of the build, whatever the C compiler. It takes the `zig` that a cross build takes (`NZ_ZIG`, next to `nzc`, the `zig` that built `nzc`, the PATH). The object is kept in the cache like a unit, so only the first such build for a target compiles it. Without a `zig` the program still builds, with a note, and its TLS calls fail with `TlsError.NotAvailable`.

**One C compiler for debug and release builds.** A debug build uses the compiler of a release build: `clang` (or `NZ_CC`) for this machine, `zig cc` (or `NZ_TARGET_CC`) for another target. Two compilers can treat undefined behaviour in C differently, so with two a program could work in a debug build and fail in a release build; one compiler removes that cause.

**TCC with `--cc tcc`.** `--cc tcc` builds a debug build for this machine with TCC, the Tiny C Compiler, which compiles C several times faster than `clang`: `NZ_TCC`, else `tcc` on the PATH (an empty `NZ_TCC` means none). TCC is optional and not bundled, and is used on x86_64 Linux. A unit TCC cannot compile is compiled with `clang` instead, with a note (`nzc: note: TCC could not compile ...`), and the next build of that unit goes to `clang` at once. Objects that TCC made are linked by TCC.

`--release` always uses `clang` (`-O2`); `--sanitize` uses `clang` with its sanitizers; another target uses `zig cc`. `NZ_CC`, when set, is the compiler of every build for this machine but one with `--cc tcc`; `NZ_TARGET_CC` is that of every other target. `--cc clang` is the default; `--cc tcc` is for a debug build for this machine only, and stops with a message when no TCC is found. TCC 0.9.28 and later write the same kind of debug information as `clang` (DWARF), with less in it: a local variable has its name, type and place but not the line of its declaration (see "Debugging"). Both compilers give a program that behaves the same: the contract of the compiler runs with `clang`, and samples of it give the same outputs with TCC.

## `--leaks` and `--sanitize`

`nzc build`, `nzc run` and `nzc test` take both.

**`--leaks`** builds the allocation report into the program. At a normal exit it prints on stderr what `NZ_ALLOC_REPORT=1` makes any program print: `nz: live native blocks = N` (only when the program used native memory), `nz: live owned objects = N` and `nz: live strings = N`. The output and the exit status of `nzc run --leaks` are those of `NZ_ALLOC_REPORT=1 nzc run`: the exit status stays the program's own, and a leak does not change it. `nzc build --leaks` writes a program that reports wherever it runs, without the variable. `nzc test` always reads the report, and a test that leaves something alive fails, so `--leaks` changes nothing there. `--leaks` does not go with `--no-runtime` (the report is part of the runtime) or `--emit-c-part`.

**`--sanitize`** builds with the address and undefined-behavior sanitizers, and on Linux the leak sanitizer, with debug info: a write past a `NativeMemory` block in `unsafe` code, or another undefined behavior, stops the program with a report and a non-zero exit status. It builds for this machine only, with this machine's C compiler: `--target` of another machine, or one built with `zig cc` (a musl target here), is refused with a message, and so is `--all-targets`. `--release --sanitize` builds optimised with the sanitizers. The sanitizers need their runtime in this machine's C compiler; without it the build stops with the C compiler's message. On macOS 26 with Apple clang 17 a program built with the address sanitizer has been seen to hang at start.

`NZ_ALLOC_REPORT=1` keeps working as before.

The calls whose form differs by system (the process id, the processor clock, the random source of `Dictionary`, `dup`) sit behind small functions of the runtime; a target that lacks one fails at run time with `NotSupportedException` when a program reaches it, not with a build error.

The code that describes the machine that *runs* the program stays host-dependent on purpose: the exit-code text of `nzc test`, the path comparison in `nzc`, and the URI style of the language server. `sizeof(nint)` and `sizeof(nuint)` are refused ("its size depends on the target"); no check or constant folding depends on the width of the pointer of the machine that runs `nzc`.

## Diagnostics for tools

**The text report.** Without `--format json` a diagnostic is a short report for a person or an agent: the problem in one line with its code, where it is, at most one fix, and where the long explanation is.

```text
error[NZ2073]: use of moved value `b`
 --> app.nz:7:10
  |
6 |     Take(b);
  |          - `b` moved here
7 |     Take(b);
  |          ^
  = help: lend it: declare the parameter as `in Box b` and pass `in b`
  = more: nzc explain NZ2073
```

The first line is the severity, the code and a title of one short sentence (`error: <title>` for a message without a code). Then the place, `--> file:line:column`, and the source lines the diagnostic points at, with `^` under the place of the problem and `-` under the related places, each with its label; `...` stands for lines left out, and a place in another file starts with `:::`. A related place outside every file is a `= note:` line. `= help:` gives the fix when there is one, and `= more:` names the command that prints the reason, the rule and, for many codes, a wrong program and its fix. A failure that is no diagnostic of the program (a file that cannot be read) is one line, `nzc: <message>`. Messages show code in backticks and name a token by the text a program writes: ``expected `;`, found `in` ``, ``expected `}`, found end of input``.

**`--format json`** prints one JSON object per diagnostic, one per line (JSON Lines), in the order the compiler found them. On `check` the objects go to stdout and nothing else is printed (no summary line, no `ok`: an empty stdout with exit status 0 is a program without diagnostics); on `build`, `run` and `test` they go to stderr, because stdout belongs to the program or the test report. A failure that is no diagnostic of the program (a file that cannot be read, the code generator's refusal, a failed C compile) is an object too, with `file` `null`. Wrong command-line arguments still print plain text and exit with status 2.

```json
{"severity":"error","code":"NZ1056","kind":"rule","message":"cannot assign `string` to `int`","file":"a.nz","line":3,"column":13,"end_line":3,"end_column":16,"related":[]}
```

| Field | Value |
|---|---|
| `severity` | `"error"` or `"warning"` (a warning still fails the command with `-Werror`) |
| `code` | `"NZ1234"`, or `null` for a message without a code |
| `kind` | `"rule"` or `"not_supported_yet"` |
| `message` | the title, without the code: the first line of the text report |
| `file` | the path as `nzc` shows it, or `null` |
| `line`, `column` | where the span starts, both 1-based; `null` without a file |
| `end_line`, `end_column` | where it ends, exclusive (the position after the last character) |
| `related` | a list of `{file, line, column, end_line, end_column, label}`: where a value moved, what keeps it borrowed |
| `label` | the label of the place of the problem, only when it has one |
| `help` | the fix, in words, only when there is one: the `= help:` line of the text report |

A column counts Unicode characters from the start of the line, as the text report and an editor do; a byte order mark takes no column and a tab is one column. There is no `fix` field: no message carries a suggestion in a structured form, and one is never guessed from the words of a message. The compiler writes this object in one place, which the [compiler API](Compiler-API.md) also gives (`Diagnostic.to_json`, since API 0.1.9), so the language server and other tools produce the same object.

**The marker for a gap.** A refusal that says the compiler does not build something yet is told apart from a rule of the language by its words: a message that contains `not supported yet` (checker: `not supported yet: ...` or `... is not supported yet`; code generator: `codegen: ... is not supported yet`) has `"kind": "not_supported_yet"`; every other diagnostic is a `"rule"`. A rule is fixed by changing the program; a gap may be closed by a later version, and its message says what to write instead where there is a way. The words are the contract: a new refusal of this kind must contain that phrase, and one function of the compiler reads it. The code of a diagnostic does not come from its words: the place that reports it gives it, and a test checks that each message still fits the pattern of its code. The code generator reports a refusal as a message without a place: `NZ9001` is `codegen: ... is not supported yet`, `NZ9002` any other code generator message (a compiler bug); neither has a span, because code generation does not keep the source place of what it refuses. A refusal that the checker can find is made by the checker instead, with a code and a place of its own, and the compiler's tests build every test program that `check` accepts and fail on a refusal of the code generator.

**`nzc explain NZ1234`** prints what a code means: its severity and title (with `..` for the parts that vary), its help, whether it is a rule or a gap, and the reason, which the title leaves out. Every code the compiler reports has one. For many codes it then gives a minimal wrong program and the fix; those are written only where they are real: the test suite checks that each wrong program gets exactly that code and each fix has no error, so a text cannot drift from the compiler. A retired or unknown code exits with status 1 and a message; `NZ1003`, `nz1003` and `1003` are the same code.

## Debugging

A debug build (`nzc build`, `nzc run` and `nzc test` without `--release`) carries the `.nz` file and line of every statement in its debug information, so gdb and lldb show NZ source: a breakpoint takes a `.nz` file and line, stepping goes from NZ line to NZ line, and a backtrace names the `.nz` file and line of each frame. This holds with TCC and with `clang`. Each file is named by its absolute path, so the debugger finds the source from any folder, and an object taken from the build cache names the file it was compiled from. A file of the standard library is named `<builtin>/std/...`, which a debugger cannot open: it shows the line number without the text.

```nz output="7\n"
package main;
import std.io.Console;

int Add(int a, int b) {
    int total = a + b;
    return total;
}

void Main(string[] args) {
    int count = 3;
    Console.WriteLine(Add(count, 4));
}
```

Saved as `main.nz` and built with `nzc build main.nz`, the program is `./main`. With gdb:

```sh
gdb ./main
(gdb) break main.nz:6
(gdb) run
(gdb) print n_total
(gdb) bt
(gdb) info locals
(gdb) next
```

With lldb:

```sh
lldb ./main
(lldb) breakpoint set --file main.nz --line 6
(lldb) run
(lldb) frame variable n_total
(lldb) bt
(lldb) next
```

**Names in the debugger.** The compiled program keeps the names of the program with a prefix, so they never meet a name of the runtime or of a system header:

| In NZ | In the debugger |
|---|---|
| a local or a parameter `count` | `n_count` |
| a field `Value` | `m_Value` |
| `this` in a method | `self` |
| a top-level function `Add` of package `main` | `f_2_4main3Add`: the number of parts of the path `main.Add`, then each part after its length |
| a method `Bump` of class `Counter` of package `main` | `M15_2_4main7Counter_1_4Bump`: the length of the class's key `2_4main7Counter`, the key, then the method's key |
| the function that makes a `Counter` and runs its field initializers | `N_2_4main7Counter` |

Every other name in a frame (`tmp_1`, `b_1`, `b_exit_1` and the like) is the compiler's: `tmp_1` holds the value of an expression. In gdb, `rbreak 3Add$` sets a breakpoint on every function whose name ends with the key of `Add`.

**Where a program stops on a failure.** An overflow, a division by zero or another failed check that nothing catches ends in `nz_panic`; an exception nobody catches ends in `nz_stop_object` (an exception of the program) or `nz_stop_uncaught` (one of the standard library). A breakpoint on them (`break nz_panic`; in lldb `breakpoint set --name nz_panic`) stops the program before it prints its message and exits, and `bt` there shows the `.nz` line that failed. Every one of them ends the program with `exit`, so `break exit` stops at any end of the program (an NZ Bare program ends through its own system call instead). The message itself names no `.nz` line, so it stays the same in a debug and a release build.

**Release builds.** `--release` builds without debug information. `--release -g` (for `build`, `run` and `test`) optimises as `--release` and adds the debug information and the `.nz` lines. With the lines the program is compiled in one unit per package, as a debug build with `clang` is, so a function is not inlined into another package. An optimised program may skip lines, run them in another order, and keep a local in no place the debugger can read. `-g` without `--release` changes nothing, as a debug build has it already; it does not go with `--emit-c-part`, which compiles nothing. Builds with and without debug information never share an object of the build cache.

**TCC.** A debug build with TCC 0.9.28 or later has the `.nz` lines, the functions and the locals, in DWARF. An older TCC writes stabs instead, which gdb reads and lldb does not. A local has no line of its declaration, and at the start of each function TCC records an empty entry with the last line it read before, which a debugger may show once on entry. For the most detail, build with `--cc clang`.

**What a debug build does not show.** The values of NZ types show as their compiled form: a `string` or a `List<T>` is a structure with its length and its bytes or items, a class is a pointer, and an optional of a struct or an enum is a structure of a flag `has` and the `value`. Code the compiler adds, as the drops at the end of a block, is shown on the line of the last statement before it.

## Always up-to-date documentation

The documents in the `docs/` folder are not written once and then left alone. Two mechanisms keep them correct.

**1. The compiler checks the code blocks.** Every code block of the guide that has the `nz` marker is checked with `nzc`:

| Block marker | Meaning |
|---|---|
| `nz` | a whole program that must pass `nzc check` |
| `nz fragment` | a piece of statements; wrapped automatically in `Main` with the `std` imports |
| `nz warning="text"` | a whole program that must pass `nzc check` without errors and produce a **warning** that contains `text` |
| `nz error="text"` | a whole program that **must fail** with a message that contains `text` |
| `nz fragment error="text"` | a piece that must fail with a message that contains `text` |
| `nz output="text"` | a whole program that passes `check`, is then **built and run**; `stdout` must be exactly `text` (`\n`, `\t`, `\\`, `\"` are interpreted) and the exit code 0 |
| `nz fragment output="text"` | a piece wrapped in `Main`, then built and run by the same rules |

The `error` marker must not be used together with `output` or `warning` in one block. An `output` block needs `clang` installed when the blocks are checked.

Each block is checked on its own, so an example made of several files is written as a `text` block.

So when the behaviour of the compiler changes, a stale example fails its check, which names the file and line.

**2. The `GEN` sections are written from code.** The keyword list, the operator precedence table, the list of CLI commands, and the standard library reference are taken straight from the tables inside the compiler. To update them, from the repository root:

```bash
nzc docs docs
```

`nzc docs` reports how many files it updated; on an up-to-date guide it reports `docs up to date (0 updated)`.

The generators available:

| Name | Content |
|---|---|
| `keywords` | the keyword list |
| `precedence` | operator precedence |
| `cli` | the `nzc` commands |
| `cli-reference` | each `nzc` command with its usage, options, environment and examples |
| `std` | built-in types and their members |

## Command reference

Every command with its usage, its options, the environment variables it reads and examples, as `nzc help <command>` prints them; written from the compiler's table.

<!-- GEN:cli-reference -->
### `nzc new`

```text
nzc new <folder> [--script]
```

Create a project in a new folder: `Package.nz` and a program.

| Option | Meaning |
|---|---|
| `--script` | Write one script file `<name>.nz` that runs on its own, instead of a project. |

```text
nzc new hello
nzc new tool --script
```

### `nzc init`

```text
nzc init [folder] [--script]
```

Create a project in an existing folder, the current one by default.

| Option | Meaning |
|---|---|
| `--script` | Write one script file `<name>.nz` that runs on its own, instead of a project. |

```text
nzc init
nzc init tools/app
```

### `nzc check`

```text
nzc check [file.nz|folder] [--target triple] [--no-runtime] [-I dir] [--verbose] [--offline] [--format human|json] [-Werror]
```

Check a file or a package and print every error, without building.

| Option | Meaning |
|---|---|
| `--target triple` | Check for another machine and its C headers: a triple or a short name. |
| `--no-runtime` | A program that links the C library only: no strings, classes or `Console`. |
| `-I dir` | Add a folder where `import c` looks for C headers (repeatable). |
| `--verbose` | Print what each `import c` header gave and each declaration that was skipped. |
| `--offline` | Fetch no dependency: use `Package.lock` and the package store only. |
| `--format human\|json` | Print diagnostics as excerpts (`human`, the default) or as JSON lines. |
| `-Werror` | Treat warnings as errors. |
| `--dump-mir` | Print the MIR of every body the borrow checker lowered (a debug aid). |

Environment: `NZ_DIAG_JSON`, `NZ_ZIG`, `NZ_CACHE_DIR`.

```text
nzc check
nzc check app.nz
nzc check src --format json
```

### `nzc build`

```text
nzc build [file.nz|folder] [-o out] [--target triple] [--all-targets] [--release] [-g] [--leaks] [--sanitize] [--rebuild] [--cc clang|tcc] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--no-runtime] [--emit-c-part out.h] [--emit-c dir] [--format human|json] [-Werror]
```

Check the program, translate it to C and compile it to an executable.

| Option | Meaning |
|---|---|
| `-o out` | The executable to write (with `--all-targets`, the folder). |
| `--target triple` | Build for another machine: a triple or a short name such as `windows`. |
| `--all-targets` | Build one executable for every target with a short name. |
| `--release` | Optimised C (`-O2`) without debug info, instead of a debug build. |
| `-g` | With `--release`, keep the debug info and the `#line` directives. |
| `--leaks` | Build in the allocation report: live objects and strings are printed at exit. |
| `--sanitize` | Build with the address and undefined-behavior sanitizers (this machine only). |
| `--rebuild` | Compile every C unit again, whatever the object cache holds. |
| `--cc clang\|tcc` | The C compiler: clang (the default) or TCC (a debug build here only). |
| `-j n` | How many C units compile at once, 1 to 64 (default: one per processor). |
| `--stack-size size` | The program's stack: bytes or `K`, `M`, `G` (64K to 1T); else `StackSize`. |
| `-L dir` | Add a folder where the linker looks for `[Link]` libraries (repeatable). |
| `-I dir` | Add a folder where `import c` looks for C headers (repeatable). |
| `--offline` | Fetch no dependency: use `Package.lock` and the package store only. |
| `--no-runtime` | A program that links the C library only: no strings, classes or `Console`. |
| `--emit-c-part out.h` | Write the C of the `[Export]` functions as a header, not an executable. |
| `--emit-c dir` | Also write the generated C files into `dir`, to read or debug them. |
| `--format human\|json` | Print diagnostics as excerpts (`human`, the default) or as JSON lines. |
| `-Werror` | Treat warnings as errors. |

Environment: `NZ_CC`, `NZ_TARGET_CC`, `NZ_TCC`, `NZ_ZIG`, `NZ_RUNTIME`, `NZ_CACHE_DIR`, `NZ_JOBS`, `NZ_DIAG_JSON`.

```text
nzc build --release
nzc build app.nz
nzc build src -o app --release
nzc build app.nz --target windows
nzc build app.nz --emit-c c-out
```

### `nzc run`

```text
nzc run [file.nz|folder] [--target triple] [--release] [-g] [--leaks] [--sanitize] [--rebuild] [--cc clang|tcc] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--no-runtime] [--format human|json] [-Werror] [-- args...]
```

Build the program in a temporary folder and run it; `--` passes arguments.

| Option | Meaning |
|---|---|
| `--target triple` | A target that runs on this machine, such as `linux-musl` or `linux-bare`. |
| `--release` | Optimised C (`-O2`) without debug info, instead of a debug build. |
| `-g` | With `--release`, keep the debug info and the `#line` directives. |
| `--leaks` | Build in the allocation report: live objects and strings are printed at exit. |
| `--sanitize` | Build with the address and undefined-behavior sanitizers (this machine only). |
| `--rebuild` | Compile every C unit again, whatever the object cache holds. |
| `--cc clang\|tcc` | The C compiler: clang (the default) or TCC (a debug build here only). |
| `-j n` | How many C units compile at once, 1 to 64 (default: one per processor). |
| `--stack-size size` | The program's stack: bytes or `K`, `M`, `G` (64K to 1T); else `StackSize`. |
| `-L dir` | Add a folder where the linker looks for `[Link]` libraries (repeatable). |
| `-I dir` | Add a folder where `import c` looks for C headers (repeatable). |
| `--offline` | Fetch no dependency: use `Package.lock` and the package store only. |
| `--no-runtime` | A program that links the C library only: no strings, classes or `Console`. |
| `--format human\|json` | Print diagnostics as excerpts (`human`, the default) or as JSON lines. |
| `-Werror` | Treat warnings as errors. |
| `-- args...` | Everything after it goes to the program as `args`, options too. |

Environment: `NZ_CC`, `NZ_TARGET_CC`, `NZ_TCC`, `NZ_ZIG`, `NZ_RUNTIME`, `NZ_CACHE_DIR`, `NZ_JOBS`, `NZ_DIAG_JSON`, `TMPDIR`, `NZ_ALLOC_REPORT`, `NZ_HASH_SEED`.

```text
nzc run
nzc run -- input.txt -v
nzc run app.nz --release -- input.txt
```

### `nzc test`

```text
nzc test [file.nz|folder] [--filter text] [--list] [--target triple] [--release] [-g] [--leaks] [--sanitize] [--rebuild] [--cc clang|tcc] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--format human|json] [-Werror]
```

Build the `[Test]` functions and run each in its own process.

| Option | Meaning |
|---|---|
| `--filter text` | Run only the tests whose name holds `text` (repeatable). |
| `--list` | Print the names of the tests that would run, one per line; build nothing. |
| `--target triple` | A target that runs on this machine, such as `linux-musl`. |
| `--release` | Optimised C (`-O2`) without debug info, instead of a debug build. |
| `-g` | With `--release`, keep the debug info and the `#line` directives. |
| `--leaks` | No effect: `test` always fails a test that leaves objects alive. |
| `--sanitize` | Build with the address and undefined-behavior sanitizers (this machine only). |
| `--rebuild` | Compile every C unit again, whatever the object cache holds. |
| `--cc clang\|tcc` | The C compiler: clang (the default) or TCC (a debug build here only). |
| `-j n` | How many C units compile at once, 1 to 64 (default: one per processor). |
| `--stack-size size` | The program's stack: bytes or `K`, `M`, `G` (64K to 1T); else `StackSize`. |
| `-L dir` | Add a folder where the linker looks for `[Link]` libraries (repeatable). |
| `-I dir` | Add a folder where `import c` looks for C headers (repeatable). |
| `--offline` | Fetch no dependency: use `Package.lock` and the package store only. |
| `--format human\|json` | Print diagnostics as excerpts (`human`, the default) or as JSON lines. |
| `-Werror` | Treat warnings as errors. |

Environment: `NZ_CC`, `NZ_TARGET_CC`, `NZ_TCC`, `NZ_ZIG`, `NZ_RUNTIME`, `NZ_CACHE_DIR`, `NZ_JOBS`, `NZ_DIAG_JSON`, `TMPDIR`, `NZ_HASH_SEED`.

```text
nzc test
nzc test src
nzc test src --filter Parse
nzc test src --list
```

### `nzc install`

```text
nzc install <file.nz|folder> [--to dir] [-g] [--rebuild] [-j n] [--stack-size size] [-L dir] [-I dir] [--offline] [--no-runtime] [--format human|json] [-Werror]
```

Build the program with `--release` and copy it into a folder of programs.

| Option | Meaning |
|---|---|
| `--to dir` | The folder to copy the program into, instead of `~/.local/bin`. |
| `-g` | With `--release`, keep the debug info and the `#line` directives. |
| `--rebuild` | Compile every C unit again, whatever the object cache holds. |
| `-j n` | How many C units compile at once, 1 to 64 (default: one per processor). |
| `--stack-size size` | The program's stack: bytes or `K`, `M`, `G` (64K to 1T); else `StackSize`. |
| `-L dir` | Add a folder where the linker looks for `[Link]` libraries (repeatable). |
| `-I dir` | Add a folder where `import c` looks for C headers (repeatable). |
| `--offline` | Fetch no dependency: use `Package.lock` and the package store only. |
| `--no-runtime` | A program that links the C library only: no strings, classes or `Console`. |
| `--format human\|json` | Print diagnostics as excerpts (`human`, the default) or as JSON lines. |
| `-Werror` | Treat warnings as errors. |

Environment: `NZ_CC`, `NZ_TARGET_CC`, `NZ_TCC`, `NZ_ZIG`, `NZ_RUNTIME`, `NZ_CACHE_DIR`, `NZ_JOBS`, `NZ_DIAG_JSON`.

```text
nzc install app.nz
nzc install src --to ~/bin
```

### `nzc clean`

```text
nzc clean [folder] [--cache]
```

Remove what `nzc build` wrote for a package, and with `--cache` the caches.

| Option | Meaning |
|---|---|
| `--cache` | Also remove the object, C header and `zig` caches (not the package store). |

Environment: `NZ_CACHE_DIR`.

```text
nzc clean
nzc clean src --cache
```

### `nzc fmt`

```text
nzc fmt [--check] <file.nz|file.md|folder>...
```

Format NZ code in place, in its one format.

| Option | Meaning |
|---|---|
| `--check` | Write nothing; list the files that would change and exit with 1 when there is one. |
| `-` | Read standard input and write the result to standard output, for editors. |

Environment: `NZ_DIAG_JSON`.

```text
nzc fmt src
nzc fmt --check README.md src
```

### `nzc docs`

```text
nzc docs <dir>
```

Refresh the `GEN` sections of the Markdown files in a folder.

```text
nzc docs docs
```

### `nzc lsp`

```text
nzc lsp
```

Run the language server over standard input and output, for an editor.

| Option | Meaning |
|---|---|
| `--stdio` | Accepted and ignored: standard input and output is the only transport. |

```text
nzc lsp
```

### `nzc <file.nz>`

```text
nzc <file.nz> [args...]
```

Run a script: `nzc app.nz a b` is `nzc run app.nz -- a b`.

### `nzc add`

```text
nzc add <url|folder> [--tag t|--commit c|--hash h] [-C folder]
```

Add a dependency to `Package.nz` and fetch it.

| Option | Meaning |
|---|---|
| `--tag t` | The git tag to depend on. |
| `--commit c` | The git commit to depend on. |
| `--hash h` | The BLAKE3 hash an archive must have. |
| `-C folder` | The project folder, instead of the current folder. |

Environment: `NZ_CACHE_DIR`.

```text
nzc add https://example.com/json.git --tag v1.2.0
nzc add ../shared
```

### `nzc remove`

```text
nzc remove <name> [-C folder]
```

Remove a dependency from `Package.nz` and `Package.lock`.

| Option | Meaning |
|---|---|
| `-C folder` | The project folder, instead of the current folder. |

```text
nzc remove json
```

### `nzc fetch`

```text
nzc fetch [-C folder]
```

Resolve the dependencies into `Package.lock` and the package store.

| Option | Meaning |
|---|---|
| `-C folder` | The project folder, instead of the current folder. |

Environment: `NZ_CACHE_DIR`.

```text
nzc fetch
nzc fetch -C tools/app
```

### `nzc update`

```text
nzc update [name...] [-C folder]
```

Resolve dependencies again, so a tag is read anew.

| Option | Meaning |
|---|---|
| `-C folder` | The project folder, instead of the current folder. |

Environment: `NZ_CACHE_DIR`.

```text
nzc update
nzc update json
```

### `nzc tree`

```text
nzc tree [-C folder]
```

Print the dependency graph that `Package.lock` records.

| Option | Meaning |
|---|---|
| `-C folder` | The project folder, instead of the current folder. |

```text
nzc tree
```

### `nzc explain`

```text
nzc explain <NZxxxx>
```

Print what a diagnostic code means, with a wrong program and the fix.

```text
nzc explain NZ1003
```

### `nzc targets`

```text
nzc targets [--format human|json]
```

List the targets of `--target`: short names, triples, and which run here.

| Option | Meaning |
|---|---|
| `--format human\|json` | Print lines of text (`human`, the default) or one JSON object. |

```text
nzc targets
nzc targets --format json
```

### `nzc env`

```text
nzc env [--format human|json]
```

Show the zig, C compiler, runtime, target and cache a build uses, and why.

| Option | Meaning |
|---|---|
| `--format human\|json` | Print lines of text (`human`, the default) or one JSON object. |

Environment: `NZ_CC`, `NZ_TARGET_CC`, `NZ_TCC`, `NZ_ZIG`, `NZ_RUNTIME`, `NZ_CACHE_DIR`.

```text
nzc env
nzc env --format json
```

### `nzc completions`

```text
nzc completions <bash|zsh|fish|powershell>
```

Print a shell script that completes the commands and options of `nzc`.

```text
nzc completions bash
nzc completions fish
```

### `nzc parse`

```text
nzc parse <file.nz>
```

Parse a file and print its syntax tree, or its syntax errors.

Environment: `NZ_DIAG_JSON`.

```text
nzc parse app.nz
```

### `nzc help`

```text
nzc help [command]
```

Print this overview, or the usage, options and description of one command.

```text
nzc help
nzc help build
```
<!-- /GEN -->
