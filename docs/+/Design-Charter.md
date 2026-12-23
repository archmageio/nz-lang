# Design Charter

NZ uses a plain brace syntax with classes, structs, interfaces and generics, and few forms of its own (`package`, `import`). Its memory model is ownership, borrowing and lifetimes. Where a concept has no syntax yet, NZ adds one form that reads like the rest of the language. A lifetime is never written with a quote mark: `'a`, and above all the combination `&'a`, is not used.

This page lists decisions that are made but **not built yet**. Everything else in this documentation describes what the compiler does today. NZ is still in development and is not stable.

| Topic | Decision | Today |
|---|---|---|
| Async | `async` and `await`: the compiler turns an `async` function into a state machine whose frame is a value. A task starts at its first poll and is move-only. Tasks run on one explicit event loop, `std.async.EventLoop`, on one thread | Built: `async` functions and methods, generic ones too, `async` methods called through an object, `async` lambdas and `async` local functions; `await`, `Task.Delay`, `Task.Yield`, `Task.Join` and `EventLoop`. Not built: `Task.Spawn`, `Task.WhenAll`, `Task.WhenAny`, `Task.Timeout` ([7.1](../07-concurrency-and-parallel-programming.md#71-concurrency)) |
| Threads | `Thread.Spawn` runs a `move` lambda on another thread; shared data that changes between threads lives in a `Mutex<T>` or `RwLock<T>` that owns it, reached through a guard that unlocks when it is dropped. Whether a type may cross threads follows from its fields | Built: `Thread.Spawn`, `Thread.Start`, `Mutex<T>`, `RwLock<T>` and the inferred rules ([7.2](../07-concurrency-and-parallel-programming.md#72-parallel-programming)). Not built: atomics and scoped threads |
