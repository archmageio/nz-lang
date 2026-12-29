<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://pub-42330cf3fbf341e59d14230c0d5d68b4.r2.dev/nz/logo/nz-logo-dark.png">
    <img src="https://pub-42330cf3fbf341e59d14230c0d5d68b4.r2.dev/nz/logo/nz-logo-light.png" alt="NZ" width="400">
  </picture>
</p>

<h1 align="center">NZ Programming Language</h1>

**NZ is a small, safe and clear language for tools and native programs. It is a personal study, and experimental.** NZ stands for North Zen.

The design goal is memory safety through **ownership** and **borrowing**, checked at compile time, with a few checks that run while the program runs (see "Why NZ" below). The goal is not fully reached: [SECURITY.md](SECURITY.md) lists the holes that are known. The syntax is a plain brace syntax with classes, structs, interfaces and generics. The compiler is written in **Zig**. It translates NZ to C, and builds the C with `clang` for this machine and with `zig cc` for another one.

> I build a language to understand what lies beneath the ones I use. NZ is not stable and not meant for production, and anything in this documentation can change.

This repository holds the language documentation only; the compiler source is not public yet. The compiler's test suite passes on macOS arm64 and Linux arm64, since version 0.0.118. Linux x86_64 was the development platform until 0.0.114; the suite has not been run there since.

```nz
package main;

import std.io.Console;

void Main(string[] args) {
    Console.WriteLine("Hello, NZ");
}
```

## Memory Model

NZ has two tiers in one language. A program may mix them per type.

| Tier | Form | Used for |
| --- | --- | --- |
| **Ownership** (default) | One owner per value, moved by default, borrowed with `in` (read) and `ref` (write). Checked at compile time | Most values |
| **ARC** (opt-in) | `Shared<T>` (one thread), `Arc<T>` (across threads), `WeakReference<T>` to break cycles | Shared structures and graphs |

- **One writer or many readers**, never both at once.
- **Lifetimes are inferred.** When a name is needed it is written with `life` and `on`, never with a quote mark such as `'a`.
- **Immutable by default.** A variable that changes is declared `mut`.
- **Deterministic cleanup.** `IDisposable`, `using` and `defer` run at a fixed point tied to ownership. When an error that nothing catches ends the program, no cleanup runs.
- **Arenas.** An `Arena` owns the values moved into it and drops them all together at the end of its block; a value of an arena is a borrow of it, so it cannot outlive it.
- **No surprise nulls.** `null` is valid only for optional types (`T?`), and a `T?` must be checked before use.

`Shared<T>` and `Arc<T>` are never the default: they are used only where they are written. Strings and function values are counted by the language itself: a copy of a computed string shares its text and adds to a count, and in a program that starts a thread that count is atomic.

## Why NZ

- **Readable.** `class`, `struct`, `interface`, generics, properties, `var`, exceptions, in a plain brace syntax.
- **Safe by ownership.** The compiler refuses a use of a moved value, a borrow that outlives its owner, and two borrows that conflict. Some checks run while the program runs: an index outside an array or list throws an exception, and a stack overflow or a conflicting change through a `RefCell<T>` stops the program with a message. Code inside an `unsafe` block is not checked this way; its author keeps it correct.
- **Predictable.** Every value has one owner, and cleanup happens at a point you can read from the code.
- **Small toolchain.** One command, `nzc`, checks, builds, runs, tests and formats a program.

## Documentation

- [NZ on one page](docs/+/Summary.md): every rule needed to write correct code, in one short page
- [Language guide](docs/README.md): the full tour of the language
- [Syntax reference](docs/+/Syntax-Reference.md): every construct with its syntax and an example
- [Grammar](docs/+/Grammar.md): the grammar in EBNF, `spec/grammar.ebnf`, checked against the compiler's parser
- [Style guide](docs/+/Style-Guide.md): names, layout, comments, ownership and errors
- [Ownership](docs/+/Ownership.md), [Memory model](docs/+/Memory-Model.md), [Null safety](docs/+/Null-Safety.md)
- [Standard library](docs/+/Standard-Library.md)
- [Compiler notes](docs/+/Compiler.md) and [Compiler API](docs/+/Compiler-API.md)

To report a security problem, see [SECURITY.md](SECURITY.md).

## License

Apache License 2.0, see [LICENSE](LICENSE). Programs you compile with NZ are yours, under any license you choose. The name "NZ" and its logos are not covered by that license; see [TRADEMARKS.md](TRADEMARKS.md). See also [NOTICE](NOTICE).
