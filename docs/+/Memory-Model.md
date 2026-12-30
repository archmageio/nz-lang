# Memory Model

Tier 1 is implemented. Ownership, moves, `in`/`ref` borrows and deterministic drops are enforced by the compiler; see [Ownership](Ownership.md) for what it really does. Strings are reference-counted and freed with their last holder; see [Ownership: Strings](Ownership.md#strings). Tier 2 (`Shared<T>`, `Arc<T>`, `WeakReference<T>` in `std.memory`) is implemented; see [Ownership: Shared objects](Ownership.md#shared-objects). What is decided and what is built is in the [Design Charter](Design-Charter.md).

The design goal of NZ is memory safety through ownership. The approach is **two layers** on top of one shared core.

## Tier 1: Ownership (the language core)

- **Move by default.** A `class` is a heap object with a single owner. A struct or union moves too, whatever it holds, unless `[#Copy]` stands above its declaration. Numbers, `bool`, `char`, enums, strings and handles copy. `[#Clone]` gives an explicit `Clone()`.
- **Read-only by default.** A variable, a parameter and the object of a method change only when written `mut` (see [Ownership: Changing a value](Ownership.md#changing-a-value-mut)).
- `in` borrows for reading, `ref` borrows for changing. A borrow is a type: `in T` and `ref T` can be parameters, locals, results and fields of a `ref struct`, so a function can return a borrow and a struct can hold one (see [Ownership](Ownership.md)). There is no `&` symbol for a borrow.
- A name writes to a value it does not own only when it was introduced with `ref`: a `ref` parameter, `ref var x = ref a[0];`, `foreach (ref var x in xs)`, `p is ref Cat c`. Without the word the name only reads.
- The core rule: one owner, and either many read borrowers **or** one writing borrower, never both.
- Lifetimes are inferred. A name is needed only when a result could borrow from more than one input, and it uses a readable word, not `'a`: `life a` among the type parameters declares a lifetime, and `on a` after a borrowed type attaches it, as in `in Token on a Find<life a>(in List<Token> on a tokens)`.
- Deterministic cleanup through `defer` and `using`.
- Objects that point at each other live in one `Table<T>`, which owns them, and refer to each other by `Id<T>`, a copyable id that throws when its element was removed (see [15.11 Tables and ids](../15-memory-management.md#1511-tables-and-ids-tablet-idt)).
- A struct that holds itself, or a large struct that should move as one pointer, lives in a `Box<T>`: one value on the heap with one owner, built in place by `new Box<T>(new T(...))` (see [15.12 Boxes](../15-memory-management.md#1512-boxes-boxt)).
- An `Arena` (`std.memory`) owns the values moved into it with `Alloc` and drops them all together when it is dropped. A value of an arena is a borrow of it, so the borrow checker refuses any use after the arena ends (see [15.13 Arenas](../15-memory-management.md#1513-arenas-arena)). Allocators passed explicitly to allocating calls do not exist yet.

## Tier 2: ARC

Library types for data that really has to be shared: `Arc<T>` (atomic, across threads), `Shared<T>` (non-atomic, one thread), and `WeakReference<T>` to break cycles.

- `new Shared<T>(v)` moves `v` into a new block. Copying a handle shares the object and increments the count; the last strong handle drops the object. The content of a handle is a class, struct, tuple, list or array; `Shared<int>` is rejected.
- A `Shared<T>` handle reaches its object for reading only: a write, a `mut` method or any other change through a handle is error NZ2872. A part that changes sits in a `Cell<T>` or `RefCell<T>`, or the whole object does (`Shared<RefCell<T>>`); the borrows of a `RefCell<T>` are checked while the program runs (always on).
- An `Arc<T>` object is read-only, and an `Arc<T>` that contains a `Shared` or a `WeakReference` (at any depth) is rejected.
- `w.TryGetTarget(out Shared<T>? s)` returns whether the object is alive, with a handle to it in `s`; `Shared.StrongCount(s)`, `Shared.WeakCount(s)` and `Arc.StrongCount(a)` are static.
- A cycle of strong handles leaks visibly (`Diag.LiveObjects()`, `nzc test`); break it with `WeakReference<T>` as the back edge.
- `Cell<T>` (plain data, copied in and out with `Get` and `Set`) and `RefCell<T>` (any other value, reached with `Borrow()` and `BorrowMut()`, its borrows checked while the program runs) let a value change through a read-only path; they are stored inline and move, and an `Arc<T>` cannot hold them, except inside a `Mutex<T>` (and a `Cell<T>` or `RefCell<T>` never inside an `RwLock<T>` there). See [Ownership: Changing a value through a read-only path](Ownership.md#changing-a-value-through-a-read-only-path-cellt-and-refcellt).
- Dropping a deep structure needs only a bounded stack, whatever its shape: a chain, a list of handles, a struct field or alternating types.
- A temporary handle lives until the end of its statement.

**Why ARC is not the default:** a count costs memory in each object and work at each copy, a cycle of counted objects leaks, and the line that frees an object is harder to see. So `Shared<T>` and `Arc<T>` are used only where they are written. Strings and function values are counted by the language itself (see [Ownership: Strings](Ownership.md#strings)).

## Without the runtime

The `no_runtime` mode forbids tier 2 at the package level. Its first form is `nzc build --no-runtime` (guide section [23.1](../23-serialization-and-interoperability.md#231-c-interop)): the program links the C library only and includes `nz_core.h`, not `nz.h`. Strings, `Console`, classes, arrays, lists and the handles are refused there; numbers, structs, pointers, statics, `extern` calls, `stackalloc` and `NativeMemory` remain, and integer arithmetic stays checked.
