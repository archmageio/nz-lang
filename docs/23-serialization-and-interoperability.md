# 23. Serialization and interoperability

> NZ is still in development and is not stable. Anything in this documentation can change.

## 23.1 C interop

### C layout: `[StructLayout]`

`[StructLayout(LayoutKind.Sequential)]` on a struct of unmanaged fields gives it C's layout: the fields in declaration order with C alignment. `Pack = n` (0 for the natural layout, 1, 2, 4, 8, 16, 32, 64, 128) lowers the alignment. The generated C checks every offset with `_Static_assert(offsetof(...))`. A struct used in a C signature must carry the attribute. The attributes come from `std.interop` (`import std.interop.*;`).

```nz output="5 8\n"
package main;

import std.io.Console;
import std.interop.*;

[StructLayout(LayoutKind.Sequential, Pack = 1)]
struct Packed {
    public byte tag;
    public int value;
}

[StructLayout(LayoutKind.Sequential)]
struct Natural {
    public byte tag;
    public int value;
}

void Main(string[] args) {
    mut int packed = 0;
    mut int natural = 0;
    unsafe {
        packed = sizeof(Packed);
        natural = sizeof(Natural);
    }
    Console.WriteLine($"{packed} {natural}");
}
```

A field that `Pack` puts below its natural alignment is used by name only: its address would be a misaligned pointer, so `&`, `fixed`, a `ref` or `in` argument, a `this ref` receiver and a method call on it are not supported yet. `char` cannot be a field of a laid-out struct (NZ's `char` is 4 bytes); use `byte`, `ushort` or `uint`. `LayoutKind.Explicit`, `[FieldOffset]`, `LayoutKind.Auto`, and the attribute on a class or a generic struct are not supported yet.

```nz error="not supported yet: the address of a packed field"
package main;

import std.interop.*;

[StructLayout(LayoutKind.Sequential, Pack = 1)]
struct Packed {
    public byte tag;
    public int value;
}

void Main(string[] args) {
    Packed p = new Packed();
    unsafe {
        int* v = &p.value;
    }
}
```

### Calling C: `extern` and `[Link]`

A C function is declared at the top level with `[Link]` and `extern`, without `static` (top-level functions take none) and without a body. The first argument names the library: `"c"` and `"m"` add nothing, any other name links `-l<name>`; `nzc build`, `run` and `test` take `-L <dir>` (repeatable) for a library outside the system folders. `EntryPoint = "name"` gives the C name when it differs. Every call is written inside `unsafe`, even without a pointer in the signature, because nothing checks the C side.

```nz output="5 4\n"
package main;

import std.io.Console;
import std.interop.*;

[Link("c")]
extern int abs(int value);

[Link("m", EntryPoint = "sqrt")]
extern double SquareRoot(double x);

void Main(string[] args) {
    mut int a = 0;
    mut double r = 0;
    unsafe {
        a = abs(-5);
        r = SquareRoot(16.0);
    }
    Console.WriteLine($"{a} {r}");
}
```

~~~nz error="calling unsafe function `abs` needs an unsafe context"
package main;

import std.interop.*;

[Link("c")]
extern int abs(int value);

void Main(string[] args) {
    int a = abs(-5);
}
~~~

A C signature takes the integer types, `float`, `double`, `bool`, pointers, enums (as their underlying type) and `[StructLayout]` structs by value or by pointer, and `void` as a result; `ref` and `in` are passed as pointers. A `[StructLayout]` struct moves when it is passed by value, as any struct does; write `[#Copy]` above it when its values are meant to be copied. Not `string`, classes, arrays, optionals, tuples, or `char` (use `byte` or `uint` for a C `char`), and no variable argument list. Two sizes to watch: NZ `bool` is C's one-byte `bool`, and NZ `long` is always 64 bits, while the size of C's `long` is not the same on every target.

Names are checked because they are written into the generated C and the link line. A C name must be a C identifier, not a C keyword and not `main`; names the generated code or the runtime use are refused. A library must be a plain name (letters, digits, `_`, `.`, `+`, `-`); a path is not supported yet. Write the C name as C code writes it, on Linux and on macOS: `nzc` adds the `_` that macOS puts before C symbols.

### Importing C headers: `import c`

`import c "header.h";` makes the declarations of a C header usable from NZ without writing a `[Link]` `extern` line for each. It stands with the other imports, after the `package` line:

```nz output="4 5 True\n"
package main;

import c "math.h";
import c "string.h";
import std.io.Console;

void Main(string[] args) {
    unsafe {
        Console.WriteLine($"{sqrt(16.0)} {strlen("hello"u8)} {sqrt(2.0) > 1.4}");
    }
}
```

A call to an imported function is written inside `unsafe`, as a call to any `extern` function is:

~~~nz error="calling unsafe function `abs` needs an unsafe context"
package main;

import c "stdlib.h";

void Main(string[] args) {
    int a = abs(-5);
}
~~~

**Linking.** The functions come from the C library unless the import names a library: `[Link("sqlite3")]` written before the line links `-lsqlite3`, as `[Link]` on an `extern` function does, and `-L <dir>` gives a folder outside the system folders. Only `Link` with the library's name may be written there.

```nz
package main;

import std.io.Console;

[Link("sqlite3")]
import c "sqlite3.h";

void Main(string[] args) {
    unsafe {
        sqlite3* db = null;
        mut int rc = sqlite3_open(":memory:"u8, &db);
        rc = sqlite3_exec(
            db,
            "CREATE TABLE t(x INTEGER); INSERT INTO t VALUES (40), (2);"u8,
            null,
            null,
            null
        );
        sqlite3_stmt* stmt = null;
        rc = sqlite3_prepare_v2(db, "SELECT SUM(x) FROM t;"u8, -1, &stmt, null);
        if (sqlite3_step(stmt) == SQLITE_ROW) {
            Console.WriteLine($"sum {sqlite3_column_int(stmt, 0)}");
        }
        sqlite3_finalize(stmt);
        sqlite3_close(db);
    }
}
```

**Finding the header.** The header is looked for as C looks for `#include "header.h"`: in the folder of the importing file, then in each folder given with `-I <dir>` (repeatable; `nzc check`, `build`, `run` and `test`), then in the folders of `CInclude` in `Package.nz` (see [20.1](20-module-system-and-visibility.md#projects-and-packagenz)), then in the C library's folders. A name with folders works: `import c "sys/stat.h";`. A header that cannot be read is an error at its import line, with the C compiler's message.

**What is imported.** The header is read for the target of `--target` (this machine without it), so sizes that differ between targets come out right: C's `long` is `long` on 64-bit Linux and macOS and `int` on Windows.

| C | NZ |
|---|---|
| a function | a `[Link]` `extern` function of the same name, `unsafe` when its signature has a pointer |
| `int`, `unsigned`, `char`, `short`, `long`, `long long`, `size_t`, `int32_t` and the other integer types | the NZ integer of the same size and sign (`int`, `uint`, `byte`, `short`, `long`, `nuint`, ...); `char` is `byte` |
| `float`, `double`, `_Bool` | `float`, `double`, `bool` |
| a pointer, `const` or not | a pointer (`const` is dropped); `char*` is `byte*`, `void*` is `void*` |
| a function pointer | `void*`: NZ has no function pointers yet; `null` can be passed |
| a struct | a `[StructLayout(LayoutKind.Sequential)]` struct with the C field names, `Pack = 1` for a packed struct; an array field `char name[8]` becomes the fields `name_0` to `name_7` |
| a struct whose fields are not known (`typedef struct sqlite3 sqlite3;`) or that has bit fields | an empty struct, used through a pointer only (`sqlite3*`) |
| a union | a struct of its size and alignment whose fields (`_0`, `_1`, ...) are its bytes as integers; it is passed by pointer |
| a `typedef` | a `type` alias (`type sqlite3_int64 = long;`) |
| an enum | its type becomes an alias of its integer type, and each enumerator an integer constant (`SHAPE_BOX`) |
| `#define` of an integer, a character or a string | a constant (`const int SQLITE_OK = 0;`, `const string SQLITE_VERSION = "3.46.1";`) |

Every imported name is public, whatever its case. A name that is a word of NZ gets a `_` at its end (a C function `lock` is called `lock_`, linked as `lock`; one more `_` when the header declares `lock_` too), and so does a field or parameter name used twice. Names that C keeps for its own library (`__x`, `_X`) are left out, except a struct that an imported declaration uses. Several `import c` lines, in one file or in many, share one set of declarations, so a declaration two headers both include (`size_t`) is imported once, and each line brings every imported name into its file; a name of the file's own package or of another import wins over it. Two headers of the same name in two folders that declare a C name differently are an error at the import of the second.

Every struct the header declares is `[#Copy]`, since C copies a struct when it is assigned or passed (see [Copying and moving](+/Ownership.md#copying-and-moving-copy)).

**What is skipped.** A declaration NZ cannot say yet is left out, and the rest of the header is still imported: a function with a variable argument list (`printf`), a global variable, a struct with a flexible array member, a `static inline` function or a function-like macro, a floating-point `#define` (`M_PI`; NZ has no floating-point constants yet), `long double` and 128-bit types, a union or a struct holding a union passed by value, a macro whose value is a pointer or a cast. `nzc check --verbose` prints, before the report, what each header gave and each declaration that was skipped, with the reason:

```text
import c "math.h": 140 functions, 0 structs, 0 unions, 0 opaque types, 2 typedefs, 60 constants; 102 skipped, 1131 with names reserved to the C library left out
  skipped `M_PI`: a floating-point constant: NZ has no floating-point constants yet
  ...
ok
```

**The cache.** The header is read with `zig translate-c`, from the Zig that `nzc` uses for cross builds (`NZ_ZIG`, else a `zig` next to `nzc`, else the one that built it, else the PATH), so it needs no other tool. Its translation is kept in the build cache (`NZ_CACHE_DIR`, else `$XDG_CACHE_HOME/nzc`, else `~/.cache/nzc`), under a key made of the header's name, the include folders, the target and the Zig, with the list of every file the header includes; the next check reads it from there while none of those files changed. `--rebuild` (`build`, `run`, `test`) reads the headers again, and deleting the cache folder is always safe. The declarations are written as an NZ file in that folder (`cimport/c-<hash>.nz`), so an error in them names a file that can be opened.

**Not supported yet:** an alias (`import c "sqlite3.h" as Sql;`), `--all-targets` with a program that imports a header (build each target with `--target`), reading headers in the language server (`nzc lsp` reports an `import c` line as not available), and the items above. One limit of `[Link]` holds too: on `wasm32-wasi` a struct with a pointer field does not build yet.

### Functions C can call: `[Export]`

`[Export("add_i32")] int AddI32(int a, int b) { ... }` at the top level is a C function of exactly that name. The C name is the one argument and is required; the signature follows the rules above, without `ref` or `in` (take a pointer); NZ code cannot call it. An export has external linkage and would replace a C function of the same name for the whole program, so its name may not be one C keeps:
- a function of the C library (`exit`, `malloc`, `fmod`, `sqrt` and its `f` and `l` forms), or a name C11 keeps for it (`str`, `mem`, `wcs`, `is` and `to` followed by a lowercase letter, `atomic_`);
- a name that starts with `_`;
- a macro or type of the C headers (`EOF`, `stdout`, any all-capitals name, any name ending in `_t`);
- a POSIX or start-up name (`bcmp`, `write`, `pthread_...`);
- a name of the NZ runtime (`nz_...`, `NZ...`).

A `[Link]` may name any of them: importing them is what it is for.

```nz
package main;

import std.interop.*;

[Export("add_i32")]
int AddI32(int a, int b) {
    return a + b;
}

void Main(string[] args) {
}
```

`nzc build file.nz --emit-c-part out.h` writes, instead of an executable, the exports and what they need as a C header: every function `static inline` and marked unused, no `main`, no `#include "nz.h"`. It is included after the runtime header and compiles under `-Wall -Wextra -Werror`. A part is C for clang or GCC: it uses `__attribute__((unused))`, `__asm__` labels and `_Static_assert`. A part works after `nz_core.h` alone or after `nz.h`; an enum's name function, which returns a `string`, is in it only after `nz.h`. Its C names carry the package path (`T_2_4main1P` is the struct `P` of package `main`), so two parts of different packages can be included together, and two parts of the same package name clash: give each part its own package. A part built with `--no-runtime` may supply `nz_panic`: it is then an ordinary external function, and the C file that includes the part defines `NZ_USER_PANIC` before `nz_core.h`.

The earlier names of these two attributes, `DllImport` and `UnmanagedCallersOnly(EntryPoint = "name")`, are errors that give the new name:

~~~nz error="`DllImport` is now `Link`"
package main;

import std.interop.*;

[DllImport("c")]
extern int abs(int value);

void Main(string[] args) { }
~~~

### Functions of a web page: `[Import]`

A program built with `--target browser` runs in a web page, and `[Import("module", "name")]` on an `extern` function makes it a function the page gives, written in JavaScript. It takes the types a `[Link]` function takes, is called in an `unsafe` context like one, and cannot also be `[Link]` or `[Export]`; the name may be left out and is then the function's own. Its `[Export]` functions are what the page calls. A program with an import builds only for WebAssembly. How the page gives the functions, and how strings cross, is in [Running in a browser](+/Compiler.md#running-in-a-browser).

```nz
package main;

import std.interop.*;

[Import("env", "twice")]
extern int Twice(int value);

[Export("twice_plus_one")]
unsafe int TwicePlusOne(int value) {
    return Twice(value) + 1;
}

void Main() {
}
```

### Without the runtime: `--no-runtime`

`nzc check`, `nzc build` and `nzc run` take `--no-runtime`: the program links the C library only, and its C includes `nz_core.h` (checked arithmetic and its failure path, optionals of the built-in types, `NativeMemory`) instead of `nz.h`. The entry point is `void Main()` or `int Main()` (the `int` is the exit status); `string[] args` needs the runtime. A `string` value or interpolation, `Console`, `Diag`, a class (also through its static members), an array, a `List<T>` or a handle, `Abort` and `Assert` are refused, each with ``needs the NZ runtime; not available with --no-runtime``. Numbers, `bool`, `char`, enums, structs of those, pointers, statics, local functions, `extern` calls, `stackalloc` and `NativeMemory` work, and integer arithmetic stays checked: an overflow prints `nz: integer overflow` and exits with 1.

Text for C is a UTF-8 literal, `"hi\n"u8` (or `U8`, also after a raw `"""..."""`). A raw literal that spans lines holds the source's line breaks, which the repository keeps as `\n` on every system (`.gitattributes`). Its type in NZ is `byte*`: a pointer to static, read-only bytes ending with a NUL, usable only inside `unsafe`, with or without the runtime. The bytes are read-only: writing through the pointer is undefined and usually crashes.

A program may supply the failure path itself: `[Export("nz_panic")] unsafe void Panic(byte* message)`, only with `--no-runtime`, once, and with exactly that signature. `message` points at read-only text, as a `u8` literal does. If the function returns, or fails itself (an overflow inside it), the program stops with exit status 1.

```text
package main;

import std.interop.*;

[Link("c")]
unsafe extern int puts(byte* s);

int Main() {
    unsafe {
        puts("hello from C"u8);
    }
    return 3;
}
```

`nzc run --no-runtime hello.nz` prints the line and exits with status 3.

### Programs without the runtime (NZ Bare)

Besides what is listed above, a program built with `--no-runtime` has unions, the interfaces of `std.core` and exceptions:

- **Unions** whose cases need nothing of the runtime work, with `switch`, `is` and patterns, and so does `Result<T, E>` of such types. A union is a tag and its case, stored in place. A case that needs the runtime (a class) is refused at the union.
- **`IDisposable`, `IComparable<T>`, `ICloneable<T>`, `IEquatable<T>` and `IFormattable`** are there. A struct implements them, and a call through a type parameter (`where T : IComparable<T>`) is a direct call. An interface value holds a class, so it stays refused. A struct with `Dispose` is dropped as with the runtime; the one difference is that a struct released while a `Dispose` runs runs its own `Dispose` at once, not after the outer one.
- **Exceptions are structs of plain data**: a struct that owns nothing and has no `Dispose`. `throw`, `catch (T e)`, `when`, `catch { }`, `throw;` and `finally` work as with the runtime. The exception is copied into the frame of the `try` that takes it, so nothing is allocated. One that nothing catches stops the program at once with ``nz: uncaught exception `T` ``, through the failure path. A class cannot be thrown (it needs the runtime), and anything else is refused with ``cannot throw `int`: without the runtime an exception is a struct of plain data``. A run-time check (an overflow, an index, a `switch` that matches nothing) is not an exception here: it always stops the program, and `catch { }` does not take it.

**NZ Bare** is a program for Linux with no C library at all. `nzc build --target linux-bare app.nz` builds one for x86_64 (`--target linux-bare-arm` for aarch64), and `nzc run --target linux-bare app.nz` runs it on an x86_64 Linux machine. The target implies `--no-runtime`. The result is a static executable with no dynamic section: `nzc` supplies its `_start`, which calls `Main` and ends the process with its status, the system calls, made directly with no C library, and the failure path, which writes `nz: <message>` to standard error. `[Export("nz_panic")]` replaces that failure path as above, and `NativeMemory` takes its memory from `mmap`, a mapping per block.

NZ Bare links no library at all, so `nzc check` and `nzc build` with `--target linux-bare` refuse an `import c` line and a `[Link]` function of the program; write such a function in NZ over `std.bare`.

The package `std.bare` gives the system calls to every program built with `--no-runtime` for Linux on x86_64 and aarch64. For any other target (`windows`, `macos`, `wasi`, `browser`) a call of one of its functions is refused when the program is checked:

| Function | What it does |
|---|---|
| `Write(int fd, byte* data, nint length)` | writes to a file descriptor (`write`); the bytes written, or a negative error number |
| `Read(int fd, byte* data, nint length)` | reads from a file descriptor (`read`); 0 at the end |
| `Exit(int status)` | ends the process at once (`exit_group`); nothing is dropped |
| `Map(nint length)` | new memory, readable, writable and zeroed (`mmap`), or null |
| `Unmap(byte* address, nint length)` | gives back what `Map` gave (`munmap`) |
| `TextLength(byte* text)` | the bytes of `text` before its first zero byte |
| `Print(byte* text)` | writes `text`, up to its first zero byte, to standard output |

The functions with a pointer in their signature are `unsafe`. A hello world:

```text
package main;

import std.bare.Print;

int Main() {
    unsafe {
        Print("Hello from NZ Bare\n"u8);
    }
    return 0;
}
```

`nzc build --target linux-bare hello.nz -o hello` writes an executable of 17 656 bytes, and one of 9 136 bytes with `--release`. Memory for a program of its own comes from `Map`. A bump allocator takes one mapping and hands out its bytes from the start:

```text
package main;

import std.bare.{Map, Unmap};

unsafe struct Bump {
    public byte* Base;
    public nint Size;
    public nint Used;
}

unsafe byte* Alloc(ref Bump b, nint size, nint align) {
    nint start = (b.Used + align - 1) & ~(align - 1);
    if (b.Base == null || start + size > b.Size) {
        return null;
    }
    b.Used = start + size;
    return b.Base + start;
}

int Main() {
    unsafe {
        mut Bump b = new Bump { Base = Map(4096), Size = 4096 };
        long* numbers = (long*)Alloc(ref b, sizeof(long) * 4, 8);
        numbers[3] = 7;
        int result = (int)numbers[3];
        Unmap(b.Base, b.Size);
        return result;
    }
}
```

It exits with status 7.

The core library of `std.core` is in every program built with `--no-runtime`, on every target: it allocates nothing, calls no C library and makes no system call. Its functions take pointers, so each call is written inside `unsafe`. A length below zero stops the program.

| Function | What it does |
|---|---|
| `CopyBytes(byte* source, byte* destination, nint length)` | copies `length` bytes; the two may overlap |
| `FillBytes(byte* destination, nint length, byte value)` | sets `length` bytes to `value` |
| `CompareBytes(byte* left, byte* right, nint length)` | compares `length` bytes as unsigned numbers: below zero, zero or above zero |
| `TryFormatLong(long value, byte* destination, nint length, out nint written)` | writes `value` in decimal; false, with nothing written, when it does not fit in `length` bytes |
| `TryFormatULong(ulong value, byte* destination, nint length, out nint written)` | the same for a `ulong` |
| `TryFormatHex(ulong value, byte* destination, nint length, out nint written)` | the same in hexadecimal, with `a` to `f` and no prefix |
| `TryParseLong(byte* source, nint length, out long value)` | reads the `length` bytes as a decimal number with an optional sign; false when they are not one or it does not fit in a `long` |

```text
package main;

import std.bare.Write;
import std.core.{TryFormatLong, TryParseLong};

int Main() {
    unsafe {
        byte* buffer = stackalloc byte[24];
        if (!TryParseLong("-1234"u8, 5, out long value)) {
            return 1;
        }
        if (TryFormatLong(value * 2, buffer, 24, out nint n)) {
            buffer[n] = 10;
            Write(1, buffer, n + 1);
        }
    }
    return 0;
}
```

`nzc run --target linux-bare numbers.nz` prints `-2468`.

Memory that something outside the program reads or changes, such as a device register mapped into memory, is read and written with `Volatile.Read` and `Volatile.Write` ([Syntax Declarations 16.9](%2B/Syntax-Declarations.md#169-volatile)), with or without the runtime.

### Not supported yet

Each of these is refused with a message that says so: function pointers (`delegate*`), `LayoutKind.Explicit` and `[FieldOffset]`, a variable `stackalloc` length, a `volatile` modifier (use `Volatile.Read` and `Volatile.Write`), pointers as type arguments, array elements, tuple elements or optional values, a C function with a variable argument list (C's `...`), `[LibraryImport]` (use `[Link]`), `fixed` on a `string`, `CallingConvention` and the other `Link` fields (the calling convention is always C's), and a library given as a path.

## 23.2 Serialization

This section is not written yet.

Previous: [22. File system and OS interaction](22-file-system-and-os-interaction.md#22-file-system-and-os-interaction) · [Contents](README.md) · Next: [24. Reflection and meta-programming](24-reflection-and-meta-programming.md#24-reflection-and-meta-programming)
