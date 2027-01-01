# 20. Module system and visibility rules

> NZ is still in development and is not stable. Anything in this documentation can change.

## 20.1 Packages

A **package** is a folder. All the `.nz` files directly inside one folder are the files of one package; a subfolder is another package. A program is the package of the folder you give to `nzc`, plus every package it imports.

```bash
nzc run examples/packages/app
```

The program in `examples/packages/` has two packages:

```text
examples/packages/
  app/main.nz          package app;
  geo/point.nz         package geo;
  geo/distance.nz      package geo;
```

```text
// examples/packages/app/main.nz
package app;

import std.io.Console;
import geo.Point;
import geo.{Origin, Distance2};

void Main(string[] args) {
    Point a = Origin();
    Point b = new Point();
    b.x = 3;
    b.y = 4;
    Console.WriteLine($"squared distance = {Distance2(in a, in b)}");
}
```

```text
// examples/packages/geo/point.nz
package geo;

public struct Point {
    public int x;
    public int y;
}

public Point Origin() {
    return new Point();
}
```

```text
// examples/packages/geo/distance.nz
package geo;

int Square(int n) {
    return n * n;
}

public int Distance2(in Point a, in Point b) {
    return Square(b.x - a.x) + Square(b.y - a.y);
}
```

It prints `squared distance = 25`. The `.nz` files of a package are read in order of their file names.

### The `package` line

Every file of a package starts with `package <name>;`. A file without one is a script, which belongs to no package (see [Scripts](#scripts)). In folder mode the name of a package is its folder: `geo/` is `geo`. A file whose `package` line says something else gets a warning, and the folder name is used (`nzc explain NZ3017` says so):

```text
warning[NZ3017]: package `application` differs from its folder `app`
```

A folder name must be a plain identifier (ASCII letters, digits and `_`, not starting with a digit), and not a reserved word. A folder called `my-app`, `2app`, `my.app` or `class` cannot be a package, for example ``folder `my-app` is not a valid package name``, and for a reserved word ``folder `class` is not a valid package name: `class` is a reserved word``. The first segment `std` is reserved for the standard library, so no package of yours can be called `std` (``the package name `std` is reserved for the standard library``).

### One namespace per package

The files of a package share one namespace. A function or type declared in `point.nz` is visible in `distance.nz` without an import (`Point` in `Distance2` above), and two files cannot declare the same name: the second is `duplicate declaration`. At the top level a declaration without `public` is **visible in the whole package**: `Square` above can be called from `point.nz` too, but not from `app`. Only what is written `public` can be imported by another package (see [20.3](#203-access-modifiers)).

Imports belong to one file. A file that does not write `import std.io.Console;` cannot use `Console`, even when another file of its package does.

### Running a folder or a file

`nzc check`, `nzc build`, `nzc run` and `nzc test` take a `.nz` file or a folder. Without one they take the current folder when it holds a `Package.nz`; the folders above it are not searched. The first word after the command is always the path, so arguments for the program follow `--`: `nzc run -- a b`. A program started by `nzc run` reads the terminal, a pipe or a file as its input and prints as it goes, like the executable itself.

- **A folder** is the entry package, and it needs a `Main`, written or made of top-level statements (see [Top-level statements](#top-level-statements)): `void Main()`, `int Main()`, `async Task Main()` or `async Task<int> Main()`, each also with `string[] args` (an `int` result is the exit status; any other return type, such as a `Result`, is refused). A folder without `Main`, such as a library, fails with `no entry point`, for `check` as well. `nzc build app` writes the executable into the package's `bin` folder, named after the package folder: `app/bin/app`, wherever you build from. The `bin` folder is created when missing. `-o` names another executable instead. An error in the program is reported before any problem with the output path; if a folder already has the executable's name, the build stops with ``cannot write the executable `app/bin/app`: a folder of that name exists; use -o``. A single file, `nzc build hello.nz`, still leaves `hello` in the current folder.
- **A file** is the entry package on its own. Its `package` line is its name (a script, without the line, is in the package `main`), and no folder name check is made. No other file of its folder is read, unless the program imports the file's own package (`package app;` in `app/main.nz` with `import app.Helper;`): then every other `.nz` file of that folder is read as part of the package, so a broken file there fails the build.

Imported packages are found from a **source root**. By default it is the folder above the entry folder: `import geo.Point;` loads the folder `geo` next to `app`, and `import a.b.C;` loads `<root>/a/b/`. When the `package` line of the entry package is dotted and the folder path ends with that name (the folder `src/app/cli` with `package app.cli;`), the source root is the path before the name (`src`), the package is `app.cli`, and no warning is given. For a file, the same rule is applied to the folder that holds it. A script, a file without a `package` line, loads its imports from its own folder instead: `tools/run.nz` with `import geo.Point;` reads `tools/geo`. There is no option to set the root.

A package that cannot be found (``package `geo` not found: no folder `<root>/geo` ``, where the message shows the whole path) or a folder with no `.nz` files is an error at the import that asked for it.

A folder that holds a `Package.nz` is a project, and its packages are found another way: see [Projects and `Package.nz`](#projects-and-packagenz).

### Scripts

A file without a `package` line is a **script**: a program of its own, in the package `main`. The other files of its folder do not see it. The package of a folder is made of the files that have a `package` line, and a script beside them is left out, so a function declared in a script is an unknown name for them. A folder with scripts only is no package (``no `.nz` files with a `package` line in `tools`; a file without one is a script, run on its own with `nzc <file.nz>` ``). A file whose first word looks like a misspelled `package`, as in `packge app;`, gets a warning, as it would otherwise be left out of its folder's package without a word (``` `packge` looks like a misspelled `package`: a file whose first word is not `package` is a script, and the package of its folder leaves it out ```).

`nzc` runs a script when its first word is a `.nz` file:

```bash
nzc greet.nz Ana "two words"
```

This is `nzc run greet.nz -- Ana "two words"`: a debug build, run at once, and every word after the file is the program's, a word that looks like an option too. The longer form stays. A file with a `package` line runs the same way, alone, and so does any file `nzc run` takes.

The first line of a script may be `#!/usr/bin/env nzc`. Marked executable with `chmod +x greet.nz`, the file then runs on its own on Linux and macOS: `./greet.nz Ana`. The line is skipped only as the first line of a file, also after a byte order mark; a `#` anywhere else is an error.

```nz output="0 arguments\n"
#!/usr/bin/env nzc
import std.io.Console;

Console.WriteLine($"{args.Length} arguments");
foreach (var name in args) {
    Console.WriteLine($"Hello, {name}");
}
```

Run as `nzc greet.nz Ana Budi`, it prints `2 arguments`, `Hello, Ana` and `Hello, Budi`.

### Top-level statements

Statements written at the top of a file, outside any function, are the body of the program's `Main`. `args` is the `string[]` of the program's arguments, and `return n;` ends the program with the exit status `n`. When a statement returns a value, `Main` returns an `int` and the end of the statements returns 0; otherwise `Main` returns nothing.

```nz output="sum 10\n"
import std.io.Console;

mut int sum = 0;
for (mut int i = 1; i <= 4; i++) {
    sum += Twice(i) / 2;
}
Console.WriteLine($"sum {sum}");
if (sum != 10) {
    return 1;
}

int Twice(int n) => n * 2;
```

**Functions** may stand between the statements and after them. They are functions of the package, as in any other file: a function does not see the locals of the statements, nor `args`. Pass the value as a parameter. A lambda written among the statements is part of them and sees their locals.

~~~nz error="`count` is a local of the top-level statements, which a function cannot see"
import std.io.Console;

int count = 3;
Show();

void Show() {
    Console.WriteLine(count);
}
~~~

**Types** come after the statements. A statement after a class, struct, interface, enum, union or `type` alias of its file is an error:

```nz error="a top-level statement must come before the type declarations of the file"
import std.io.Console;

Console.WriteLine("first");

class Point { }

Console.WriteLine("second");
```

**One file, and no `Main`.** At most one file of a program has top-level statements, and it is a file of the entry package (``top-level statements are in `a.nz` and `b.nz`; only one file of a program may have them``, ``top-level statements are allowed only in the entry package; `geo` is an imported package``). A program with them has no written `Main`:

~~~nz error="the program has top-level statements and a `Main`"
import std.io.Console;

Console.WriteLine("here");

void Main(string[] args) { }
~~~

A file with a `package` line may have top-level statements too: `package main;`, then the imports, then the statements.

### Projects and `Package.nz`

A project's packages live at its root folder by default, as described above. A project that puts them in a folder of their own, such as `src`, says so in a **manifest**: a file `Package.nz` at the project's root folder. The manifest also holds the project's name, its version and the packages it depends on.

```text
hello/
  Package.nz           the manifest
  src/main.nz          package main;
  src/geo/point.nz     package geo;
```

`Package.nz` is NZ, limited to one declaration whose value is an object initializer of the library type `PackageManifest`, with constant values:

```nz output=""
PackageManifest manifest = new PackageManifest {
    Name = "hello",
    Version = "0.1.0",
    Source = "src",
    Dependencies = [
        new PackageDependency {
            Name = "json",
            Git = "https://example.com/json.git",
            Tag = "v1.2.0"
        },
    ],
};
```

| Member | Value |
|---|---|
| `Name` | the project's name, a string that is not empty; required |
| `Version` | the project's version, a string |
| `Source` | the folder of the packages, below the root, as `src` or `src/app`: folder names joined by `/`, without `.`, `..`, `\`, a leading `/` or a drive (`C:`); the root itself when left out |
| `Dependencies` | the packages the project depends on, each `new PackageDependency { Name = "json", ... }` with its source: `Git` with `Tag` or `Commit`, `Path`, or `Url` with `Hash` (see [10.1](10-package-manager.md#101-packages-and-dependencies)) |
| `CInclude` | folders below the root where `import c` looks for C headers: `["include", "vendor/sqlite"]` (see [23.1](23-serialization-and-interoperability.md#importing-c-headers-import-c)) |
| `StackSize` | the stack the program runs on, in bytes, an integer literal from 65536 (64K) to 1099511627776 (1T): `268435456` for 256M; `--stack-size` of `nzc build`, `run` and `test` comes first (see [Appendix B](appendix-b-current-behavior.md)) |

`nzc` reads the manifest by parsing it, never by running it, so a tool can read it safely. Every value is a string literal (`StackSize` an integer literal): a call, a name, an interpolated string or an operator is refused (``the value of `Name` in `Package.nz` must be a string literal: nzc reads the file without running it``), and so is anything else in the file: a `package` line, an import, a second declaration, a function. The file has no `package` line, so it is a script that checks, and the folder's packages never see it.

`nzc check`, `build`, `run` and `test` on the project's folder (`nzc run hello`, or `nzc run` inside it) read the manifest first:

- The **entry package** is `main`: the files of the source folder that have a `package` line. They declare `package main;`; a file there with another name gets a warning, and `main` is used.
- **Imports** load from the source folder: `import geo.Point;` reads `src/geo`.
- **One place** for the entry package: with a source folder other than the root, a file at the root with `package main;` is an error (``` `package main` in `main.nz` at the project root is outside the source folder `src` that `Package.nz` names; keep the entry package in one place, in `src` ```).
- `nzc build hello` writes `hello/bin/hello`, named after the project's folder.
- **Dependencies** are resolved first, from `Package.lock` (written when there is none), and fetched into the package store when it lacks them; their packages are imported by name, `import json.Reader;` (see [10.1](10-package-manager.md#101-packages-and-dependencies)). `nzc check` prints the manifest before `ok`, with the commit a git tag gave:

```text
package `hello` 0.1.0, source folder `src`
dependency `json`: git `https://example.com/json.git` tag `v1.2.0`, commit 4f2a9c0e5b7d
ok
```

A folder without `Package.nz` works as before: it is the entry package, and its imports load from the folder above it.

## 20.2 Imports

### Import forms

| Form | Brings in |
|---|---|
| `import geo.Point;` | `Point` |
| `import geo.Point as P;` | `Point`, under the name `P` |
| `import geo.{Point, Origin};` | each name of the group |
| `import geo.*;` | every public name of `geo` (a glob) |

An import names a package and a declaration (`import geo;` is an error). The standard library is a set of built-in packages (`std.io`, `std.collections`, see [Appendix A](appendix-a-standard-library.md#appendix-a-standard-library-reference)) and takes the same four forms. An alias works on one name only: `import geo.* as G;` is an error.

```nz output="3\n"
package main;

import std.io.Console;
import std.collections.List as Seq;

void Main(string[] args) {
    mut Seq<int> numbers = new Seq<int>();
    numbers.Add(1);
    numbers.Add(2);
    numbers.Add(3);
    Console.WriteLine($"{numbers.Count}");
}
```

A name used with its package (`geo.Point p;`) without importing it is an error that suggests the import: ``unknown type `geo.Point`; import it with `import geo.Point;` ``.

**Globs.** A name has a rank in each file. Declarations of the file's own package (in any file), explicit imports and aliases are the highest rank, and they win over a glob: `import geo.*;` never hides your own `Point`, and `import geo.Point;` beats a glob that also holds a `Point`. A glob comes next. When two globs bring in different declarations with one name, there is no error at the imports; the error appears where the name is used, and it names the packages:

```text
`Thing` is ambiguous: it is declared in `p` and `q`, both imported with `.*`; import it by name or with an alias
```

An alias or an import by name fixes it (`import p.Thing;`). Importing the same package with `.*` twice, or importing the same name twice, is an error.

An import of the package of the file itself has no effect, since its names are already visible; it is a warning (`this import names the package of this file and has no effect`), and a glob of the own package brings in nothing. An alias that differs from the name does work (`import app.Helper as H;`), as a second name.

```nz warning="has no effect"
package main;

import main.Helper;

class Helper { }

void Main(string[] args) { }
```

An import of a name that the file's own package also declares is an error at the import (``the import of `geo.Point` clashes with `Point` declared in package `app` ``).

### Import cycles

Packages cannot import each other, directly or through other packages. The compiler reports one error per group of packages that import each other in a circle, naming the shortest cycle:

```text
error[NZ3011]: import cycle: `p` imports `q`, which imports `p`
```

Importing a package of the standard library takes no part in a cycle.

## 20.3 Access modifiers

Two rules govern a name, and they are separate. **Access** says which code may use a declaration: it is written with a keyword. **Casing** is how a name is spelled: it follows the kind of declaration, and the compiler checks it. The first letter of a name never sets access.

### Access

| Keyword | Who may use it |
|---|---|
| `public` | any code, in any package |
| `private` | only the type it is declared in |
| no keyword, on a member | only the type it is declared in, as `private` |
| no keyword, on a top-level declaration | only its own package |

A member here is a field, method, property, event, constructor or indexer. Interface members are public. Local variables have no access keyword.

```nz error="local"
package main;

class Counter {
    int count;
}

void Main(string[] args) {
    var c = new Counter();
    int n = c.count;
}
```

A declaration that another package can use must not show, in its signature, a type that package cannot name: a `public` method of a `public` class that returns a type without `public` is an error (NZ4950). The check holds in every package, `main` included.

### Casing

| Starts with an uppercase letter | Starts with a lowercase letter or `_` |
|---|---|
| types, methods, functions, local functions, properties, events, constants, delegates, type aliases | fields, statics, parameters, locals |

A name of the wrong case is an error that names the spelling to write: NZ0563 for a name that must start with an uppercase letter, NZ0564 for one that must start with a lowercase letter. Names are ASCII.

```nz error="must start with an uppercase letter"
package main;

public int add() { return 1; }

void Main(string[] args) { }
```

The names that `import c` brings in, and `extern` functions and their parameters, keep the spelling of the C code and are not checked. Every name that `import c` brings in is public.

### Fields of a class

A class keeps its fields to itself. A public instance field of a class is an error (NZ0565): keep the field private and show it with a public property. The fields of a struct or a record may be public. The standard library has two public class fields, `Box<T>.value` and the `value` of a lock guard, because they are read, written and lent with `in` and `ref`, which a property cannot be.

```nz
package main;

class Counter {
    public int Count { get; set; }
}

void Main(string[] args) {
    var c = new Counter();
    int n = c.Count;
}
```

### Across two packages

A project with the packages `main` and `geo`. `Point` and the members that `main` uses are `public`; the field `moves` has no keyword and stays inside `Point`:

```text
proj/
  main/main.nz     package main;
  geo/point.nz     package geo;
```

```text
package geo;

public class Point {
    int moves;

    public int X { get; private set; }
    public int Y { get; private set; }

    public Point(int x, int y) {
        X = x;
        Y = y;
    }

    public mut void Shift(int dx) {
        X += dx;
        moves++;
    }

    public int Moves() => moves;
}
```

```text
package main;

import std.io.Console;
import geo.Point;

class Walker {
    public static int Walk(ref Point p) {
        p.Shift(2);
        return p.X;
    }
}

void Main(string[] args) {
    mut var p = new Point(1, 2);
    Console.WriteLine(Walker.Walk(ref p));
    Console.WriteLine(p.Moves());
}
```

`nzc run main` in `proj` prints `3` and `1`. In `main`, `p.moves` is an error (``member `moves` is local to `Point` ``), and so is `p.X = 5`, as the `set` of `X` is private to `Point`.

Previous: [19. Design patterns](19-design-patterns.md#19-design-patterns) · [Contents](README.md) · Next: [21. Networking fundamentals](21-networking-fundamentals.md#21-networking-fundamentals)
