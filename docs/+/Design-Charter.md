# Design Charter

NZ uses a plain brace syntax with classes, structs, interfaces and generics, and few forms of its own (`package`, `import`). Its memory model is ownership, borrowing and lifetimes. Where a concept has no syntax yet, NZ adds one form that reads like the rest of the language. A lifetime is never written with a quote mark: `'a`, and above all the combination `&'a`, is not used.

This page lists decisions that are made but **not built yet**. Everything else in this documentation describes what the compiler does today. NZ is still in development and is not stable.

| Topic | Decision | Today |
|---|---|---|
| `Shared<T>` | A `Shared<T>` object is read-only through its handles. A part that has to change through a handle is a `Cell<T>` or a `RefCell<T>` | A `Shared<T>` object can still be changed through any handle; changing a part that is lent stops the program while it runs ([Memory Model](Memory-Model.md#tier-2-arc)) |
| Async | `async` and `await`: the compiler turns an `async` function into a state machine whose frame is a value. A task starts at its first poll and is move-only. Tasks run on one explicit event loop, `std.async.EventLoop`, on one thread | `async` and `await` are reserved words, and using one is an error |
| Threads | `Task.Run` runs work on another thread; shared data that changes between threads lives in a `Mutex<T>` that owns it, used with `lock (m)`. Whether a type may cross threads follows from its fields | There is no `Task` and no `Mutex<T>`, so a program runs on one thread. `Arc<T>` handles exist and are read-only ([Ownership: Shared objects](Ownership.md#shared-objects)) |
