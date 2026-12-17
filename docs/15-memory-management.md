# 15. Memory management

> NZ is still in development and is not stable. Anything in this documentation can change.

The guides [Ownership](+/Ownership.md) and [Memory Model](+/Memory-Model.md) are the full reference for this chapter.

## 15.1 Memory by ownership

NZ uses two memory tiers layered on top of one shared core, not global modes:

| Tier | Form | Used for |
|---|---|---|
| 1. Ownership | ownership and borrowing | kernels, game loops, hot paths |
| 2. ARC | `Arc<T>`, `Shared<T>`, `WeakReference<T>` | shared structures, graphs |

The explanation and the design reasons are in [Memory Model](+/Memory-Model.md).

## 15.2 How memory is managed: stack, heap, deterministic drop, drop order

The rules are in [Ownership: Freed at scope exit](+/Ownership.md#freed-at-scope-exit) and [The order inside one drop](+/Ownership.md#the-order-inside-one-drop).

- **Freed at scope exit.** Owned objects are freed when the owner leaves scope, is replaced or is moved into a consuming call; `defer`s and drops of a scope run in one reverse registration order. Inside one drop the object is freed first, then its fields in declaration order, each completely before the next (see [Ownership: The order inside one drop](+/Ownership.md#the-order-inside-one-drop)). Strings are reference-counted: every holder keeps a count and the last one frees the bytes (see [Ownership: Strings](+/Ownership.md#strings)).

Outline:

- The stack and the heap
- Deterministic drop
- Drop order

## 15.3 Ownership and moves

The core tier of the memory model is checked by the compiler. The full description, with every rule and error, is in [Ownership](+/Ownership.md). In short:

- **One owner.** A class object, list or array has one owner. Assigning it or passing it without a modifier **moves** it, and using the old variable is an error:

```nz error="moved"
package main;

class Box {
    int N;
}

void Take(Box b) { }

void Main(string[] args) {
    var b = new Box();
    Take(b);
    Take(b);
}
```

- **Moving out of a field or a list element is an error**: the object or list keeps owning it. `var t = l[i];` of a class element is a read-only alias of the element that ends when the collection may change (see Ownership, "Reading an element through an alias").

- **A union moves as a whole.** A union whose cases are all `Copy` is `Copy`, one with a string case (and no owned one) is counted like a struct of strings, and any other is owned; dropping it drops the case it holds. A `switch` or `is` borrows the union it tests, and a binding (`Cat c`) borrows the case, so a case cannot be moved out of a union.
- **Generics are checked once**, with `T` as an owned type. A generic function that takes an element out of `List<T>` is refused even if only `int` uses it.
- Forms the checker cannot prove safe are refused with `not supported yet:` and a way to rewrite them. The words are a marker: they mean a gap in the compiler, not a rule of the language, and `nzc check --format json` reports such a diagnostic with `"kind": "not_supported_yet"` (see [Compiler](+/Compiler.md#diagnostics-for-tools)).

## 15.4 Borrowing (`in`, `ref`, loans, aliases)

The rules are in [Ownership: Borrowing](+/Ownership.md#borrowing-in-and-ref) and [One writer or many readers](+/Ownership.md#one-writer-or-many-readers).

- **Borrowing lasts one call.** `in` lends for reading, `ref` lends for writing; there are no local borrows. An `in` parameter is a read-only reference, also for value types: a change to the caller's storage during the call (by an `unsafe` callee writing a static, or through another handle to a shared object) is seen through it, except through an `in string`, which keeps the value the call started with (see [Ownership: Strings](+/Ownership.md#strings)). One `ref` (or moved) argument cannot share storage with another argument of the same call, and a `foreach` freezes the collection it walks.
- **Local functions borrow what they read.** A local function reads the variables around it as a read-only borrow that lasts for each call; it cannot move, assign or lend them by `ref`, and each call counts as a read of every variable it reads ([Ownership](+/Ownership.md)).

Outline:

- `in` and `ref`
- Loans
- Aliases

## 15.5 Reference counting (`Shared<T>`, `Arc<T>`, `WeakReference<T>`)

The full rules are in [Ownership: Shared objects](+/Ownership.md#shared-objects).

Tier 2 lives in `std.memory`:
- `Shared<T>` shares an object on one thread;
- `Arc<T>` shares a read-only object, with atomic counts;
- `WeakReference<T>` reaches a `Shared<T>` object without keeping it alive.

`new Shared<T>(v)` moves `v` in, and copying a handle shares the object and counts it. The object changes through any handle, whose members, indexer and `foreach` reach the payload. Borrows of its owned parts are checked when the program runs, and a change while one is lent stops the program. `w.TryGetTarget()` gives a `Shared<T>?`, and `Shared.StrongCount(s)` reads the count. Cycles of strong handles leak visibly (live count, `nzc test`); a `WeakReference<T>` back edge breaks them. The rules, with examples, are in [Ownership: Shared objects](+/Ownership.md#shared-objects), and `examples/graph.nz` is a whole program.

## 15.6 Unsafe memory

Pointer types are in [1.1.4 Pointer](01-basic.md#114-pointer), mutable statics in [5.16 Static](05-object-oriented-programming.md#516-static), and calling C in [23.1 C interop](23-serialization-and-interoperability.md#231-c-interop).

Inside `unsafe`, NZ has systems features: pointers, `&`, `fixed`, `stackalloc`, manual memory, C layouts, calls into C and functions C can call. Everything else stays checked inside `unsafe`: types, definite assignment, null safety, integer overflow, array and list indexes, and the ownership of managed values (classes, strings, arrays, lists, owned structs). What `unsafe` turns on is listed in [Ownership](+/Ownership.md#pointers-and-fixed), with why managed values stay sound.

### Taking an address

`&` takes the address of a local, a value parameter, a field of a struct local, or a mutable static. A field of a class object, an array element and a `ref` or `in` parameter live in storage an owner can free, so their address is taken with `fixed`:

```nz output="6 9\n"
package main;

import std.io.Console;

struct Point {
    public int X;
    public int Y;
}

void Main(string[] args) {
    int[] values = new int[3];
    int sum = 0;
    unsafe {
        fixed (int* p = values) {
            for (int i = 0; i < 3; i++) {
                p[i] = i + 1;
            }
        }
        Point pt = new Point();
        Point* q = &pt;
        q->Y = 9;
        int* s = &sum;
        *s = values[0] + values[1] + values[2];
        Console.WriteLine($"{sum} {pt.Y}");
    }
}
```

`fixed (int* p = arr)` points at the first element, `fixed (int* p = &obj.X)` at a field, and `fixed (byte* p = "abc"u8)` at a UTF-8 literal. The variable is a pointer, and an expression that is already a pointer is not fixed again. For the block, the root object is **frozen**: moving it, assigning it, dropping it, passing it by `ref`, or calling a method that may replace what is fixed are errors, while reading and writing its fields stays allowed. The `fixed` pointer itself cannot be changed. Two limits: a second `Shared<T>` or `Arc<T>` handle to the same object is not frozen, and `fixed` on a `string` is not supported yet (NZ strings are UTF-8).

`&` of a captured local is refused only inside the local function that captures it; the enclosing function may take it, which is sound because captures are addresses of stack storage that never moves. And `&` takes a mutable static directly.

### `stackalloc`

`byte* buf = stackalloc byte[64];` and `byte* s = stackalloc byte[] { 104, 105, 0 };` allocate on the stack. The buffer lives until the function returns, also when it is allocated in an inner block, and it is zeroed. The length must be a constant, and a `stackalloc` stands only as the initializer of a pointer local. Inside a loop each pass takes more stack, so the compiler warns:

~~~nz warning="`stackalloc` in a loop"
package main;

void Main(string[] args) {
    unsafe {
        for (int i = 0; i < 3; i++) {
            byte* p = stackalloc byte[16];
            p[0] = 1;
        }
    }
}
~~~

A buffer too large for the stack ends the program with a crash, with no `nz:` message.

### Manual memory: `NativeMemory`

`import std.interop.NativeMemory;` gives six functions, inside `unsafe`: `Alloc(nuint size)`, `AllocZeroed(nuint count, nuint size)`, `Realloc(void* p, nuint size)`, `Free(void* p)`, `Copy(void* source, void* destination, nuint size)` and `Clear(void* p, nuint size)`. Out of memory stops the program with `nz: out of memory`. The runtime counts the blocks: `NZ_ALLOC_REPORT=1` prints `nz: live native blocks = N` before the owned-objects line, and `nzc test` fails a test that leaves a block, with both counts when it leaks both.

```nz output="104 105 30\n"
package main;

import std.io.Console;
import std.interop.NativeMemory;

void Main(string[] args) {
    unsafe {
        byte* text = stackalloc byte[] { 104, 105, 0 };
        long* numbers = (long*)NativeMemory.Alloc((nuint)(sizeof(long) * 3));
        for (int i = 0; i < 3; i++) {
            numbers[i] = (i + 1) * 5;
        }
        long total = numbers[0] + numbers[1] + numbers[2];
        NativeMemory.Free(numbers);
        Console.WriteLine($"{text[0]} {text[1]} {total}");
    }
}
```

### The `unsafe` keyword

- **`unsafe`** is valid on functions, methods, classes and structs. It allows the use of mutable statics and the systems features of [15.6](#156-unsafe-memory) (pointers, `stackalloc`, `NativeMemory`, calls into C): the ownership and borrowing rules are not suspended inside it.
- **Calling an `unsafe` function needs `unsafe`.** A call of an `unsafe` function or method, or of any method of an `unsafe` class or struct, is written inside an `unsafe` block or inside a function, method or type marked `unsafe`: ``calling unsafe function `Bump` needs an unsafe context; wrap the call in `unsafe { }` ``. So is `new T()` when a field initializer of an `unsafe` type `T` is not a constant expression (it calls something, creates an object with `new`, or writes or reads a static). The rule is lexical: a function that is not `unsafe` stays safe, whoever calls it, and the need does not spread to its callers.
- **The `unsafe` block is the vouch point.** The programmer who writes `unsafe { }` vouches for what is inside it, wherever the block appears. The checker sees one function at a time, so a safe function that contains an `unsafe` block which assigns a static is as dangerous to a caller lending it that static (by `in`, `ref` or as a receiver) as an `unsafe` function is: the lent value is freed under the caller. Writing the block is taking on that responsibility.

## 15.7 Memory problems and how NZ prevents them

This section is not written yet.

Outline:

- Leaks
- Double free
- Use after free
- Cycles

## 15.8 Detecting leaks: sanitizer and trace modes

This section is not written yet.

Outline:

- The leak rule of `nzc test`
- `Diag.LiveObjects()`
- Sanitizers

## 15.9 Memory layout and limits

This section is not written yet.

Outline:

- Layout of classes, structs and unions
- Stack size
- Limits

## 15.10 How NZ frees memory

This section is not written yet.

Outline:

- When an owned value is freed
- What runs when a value is dropped

## 15.11 Tables and ids (`Table<T>`, `Id<T>`)

Objects that point at each other (the nodes of a graph, the entities of a game, rows that refer to other rows) cannot own each other, since each object has one owner. Put them all in one `Table<T>`, which owns every value, and let them refer to each other by `Id<T>`. This is the pattern of an entity component system. Both types are in `std.collections`.

- **The table owns its values.** `Id<T> Add(T value)` moves the value in and gives its id. The table drops every value it still holds when it is dropped, each exactly once.
- **An id is plain data.** `Id<T>` is a slot number and a generation. It copies like an `int`, compares with `==` and `!=`, prints as `Id(slot, generation)`, and can be stored in fields, lists and other objects. It owns nothing, so a cycle of ids is no leak. `default(Id<T>)` is `Id(0, 0)`, which never refers to an element.
- **`table[id]` is the element in place**: it is read, written (`table[id] = v` drops the old value) and lent as a list element is. `T Remove(Id<T> id)` moves the value out to the caller. `bool Contains(Id<T> id)` and `int Count` look without changing anything.
- **A stale id throws.** After `Remove`, the slot is used again by a later `Add` with the next generation, so the old id no longer matches it. `table[id]`, an assignment through it and `Remove` with an id that refers to no live element throw `InvalidOperationException`; `Contains` gives `false`.
- **`foreach`** over a table visits the values in slot order. As for every collection, the table cannot change during the loop. `table.Ids` is a new list of the ids of the values, so a loop over it may add and remove elements.
- An `Id<A>` is not an `Id<B>`: using an id on a table of another element type is a type error. An id of one table used on another table of the same element type is not detected; it may name an element there.

A graph whose nodes point at each other, a cycle included:

```nz output="a: b c\nb: c\nc: a\nafter removing b\na: (removed) c\nc: a\n"
package main;
import std.io.Console;
import std.collections.List;
import std.collections.Table;
import std.collections.Id;

public class Node {
    public string Name;
    public List<Id<Node>> Edges = new List<Id<Node>>();
    public Node(string name) { Name = name; }
}

void Print(in Table<Node> graph) {
    foreach (Id<Node> id in graph.Ids) {
        mut string line = graph[id].Name + ":";
        foreach (Id<Node> to in graph[id].Edges) {
            line += graph.Contains(to) ? " " + graph[to].Name : " (removed)";
        }
        Console.WriteLine(line);
    }
}

void Main(string[] args) {
    mut var graph = new Table<Node>();
    Id<Node> a = graph.Add(new Node("a"));
    Id<Node> b = graph.Add(new Node("b"));
    Id<Node> c = graph.Add(new Node("c"));
    graph[a].Edges.Add(b);
    graph[a].Edges.Add(c);
    graph[b].Edges.Add(c);
    graph[c].Edges.Add(a);
    Print(in graph);
    graph.Remove(b);
    Console.WriteLine("after removing b");
    Print(in graph);
}
```

A removed slot is used again, and the old id is stale:

```nz output="Id(0, 1) Id(0, 2) False\nId(0, 1) does not refer to a live element of the table.\n"
package main;
import std.io.Console;
import std.collections.Table;
import std.collections.Id;

void Main(string[] args) {
    mut var names = new Table<string>();
    Id<string> first = names.Add("first");
    names.Remove(first);
    Id<string> second = names.Add("second");
    Console.WriteLine($"{first} {second} {names.Contains(first)}");
    try {
        Console.WriteLine(names[first]);
    } catch (InvalidOperationException e) {
        Console.WriteLine(e.Message);
    }
}
```

Without a `catch`, the program stops with `nz: InvalidOperationException: Id(0, 1) does not refer to a live element of the table.`

`Add` moves its value, as every call that keeps a value does:

~~~nz error="use of moved value `n`"
package main;
import std.io.Console;
import std.collections.Table;

public class Node {
    public string Name = "n";
}

void Main(string[] args) {
    mut var nodes = new Table<Node>();
    var n = new Node();
    nodes.Add(n);
    Console.WriteLine(n.Name);
}
~~~

An element read into a variable is an alias of the element, as for a list, and it ends when the table changes:

```nz error="read the element again after changing the collection"
package main;
import std.io.Console;
import std.collections.Table;

public class Node {
    public string Name = "n";
}

void Main(string[] args) {
    mut var nodes = new Table<Node>();
    var id = nodes.Add(new Node());
    var node = nodes[id];
    nodes.Remove(id);
    Console.WriteLine(node.Name);
}
```

An id of one element type does not fit a table of another:

~~~nz error="index must be `Id<B>`, found `Id<A>`"
package main;
import std.collections.Table;
import std.collections.Id;

public class A { }
public class B { }

void Main(string[] args) {
    var tableA = new Table<A>();
    var tableB = new Table<B>();
    Id<A> a = tableA.Add(new A());
    B b = tableB[a];
}
~~~

**Names.** `Table` and `Id` are imported like the other collections (`import std.collections.Table;`). A program may declare its own `Id` (a class, a struct or a generic function): without an import of `std.collections.Id`, the name is the program's, and the ids that `Add` gives keep the library type. Imported with `std.collections.*`, the library names rank below the program's own, so the program's `Id` still wins. Importing `std.collections.Id` by name beside a declaration of `Id` in the same package is an error at the import.

Not supported yet: `?[` on a table (check it for `null` and index it), an `Id<T>` as a `Dictionary` key or a `HashSet` element, and a `Table<T>` of strings inside an `Arc<T>`.

Previous: [14. Preprocessor directives](14-preprocessor-directives.md#14-preprocessor-directives) · [Contents](README.md) · Next: [16. Performance engineering](16-performance-engineering.md#16-performance-engineering)
