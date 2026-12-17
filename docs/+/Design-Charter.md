# Design Charter

NZ uses a plain brace syntax with classes, structs, interfaces and generics, and few forms of its own (`package`, `import`). Its memory model is ownership, borrowing and lifetimes. Where a concept has no syntax yet, NZ adds one form that reads like the rest of the language. A lifetime is never written with a quote mark: `'a`, and above all the combination `&'a`, is not used.

This page lists decisions that are made but **not implemented yet**. Everything else in this documentation describes what the compiler does today. NZ is still in development and is not stable.

| Topic | Decision | Today |
|---|---|---|
| Lifetimes | Borrow types `&T` and `&mut T`; `in`, `ref` and `out` stay as parameter modes; a lifetime is declared with `life` and attached with `on`: `&Token on a Find<life a>(in List<Token> on a tokens)` | A borrow lasts one call and cannot be kept or returned |
| Mutability | Immutable by default, `mut` to change a local or a field | Variables are mutable |
| Errors | `try`/`catch` is the main way to report an error; abort and panic (`Abort`, `Assert`, a failed `Dispose`, out of memory) are the last resort; expected failures use `bool TryExample(..., out T)`; `Result` stays an optional library type | `catch` is not generated yet; `Try` members return `Result` |
| Overflow | A catchable `OverflowException` | Integer overflow stops the program |
| Strings | UTF-16 semantics | UTF-8 bytes |
| Finalizer | `~T()` next to `IDisposable`, run at the deterministic drop | Refused |
| Root type | `object` is the root; `==` on a class compares identity unless the class defines `operator ==` | No root type |
| Copying | A struct whose fields are all plain data copies by itself; any other value moves; `derive(Clone)` and `ICloneable<T>` give an explicit `Clone()` | `derive(Clone)` and `ICloneable<T>` work ([Ownership](Ownership.md#copies-and-clone)); a struct whose owned members are only strings, handles or function values is still copied |
| `Box<T>` | Added, for recursive structs and a struct on the heap | `Box<T>` works ([15.12 Boxes](../15-memory-management.md#1512-boxes-boxt)) |
| Statics | Constants only; mutable statics through `unsafe` | As described |

Threads and `Mutex<T>` and the lifetime work are scheduled for the first release after 0.1.
