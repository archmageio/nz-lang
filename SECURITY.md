# Security

NZ is experimental and not meant for production. Reports of security problems are still welcome.

## What counts

- A program without `unsafe` that `nzc` accepts and that corrupts memory when it runs: it reads or writes freed memory, or memory outside a value.
- A source file that crashes `nzc`, or makes `nzc` run code while it checks or builds the file.
- A fault in the runtime library that a program without `unsafe` can reach, such as an overflow in the string, file or network functions.

No memory hole outside `unsafe` is known in nzc 0.0.139.

Three are fixed in 0.0.139. All three are in 0.0.138 and earlier versions, and were found on 2027-01-01 and 2027-01-02. Each reads an object that is not there yet, which ends the program with a segmentation fault:

- A `required` member could be read before it had a value: `new B()` did not ask for one that the base class declares, `where T : new()` accepted a type with one, a constructor could read it after `: this(...)` or in a derived class, and `Dispose` ran on an object when a value of its object initializer threw.
- A lambda in a constructor, or a local function used as a value there, could read a field before its first assignment, as in `Action f = () => Console.WriteLine(l.S); f(); l = new L();`.
- The object initializer ran although the constructor had thrown, and stored its values in an object that did not exist.

One is fixed in 0.0.137. It is in 0.0.136 and earlier versions, and was found on 2026-12-31: a value that the condition of a loop tests with a variable was dropped only after the condition had made the next one. With a `ref struct G` whose `Dispose` reads what it borrows, `while (Rep(ref b) && Mk(in b) is G g) { }` read the value that `Rep` had replaced and freed.

Two are fixed in 0.0.136. Both are in 0.0.135 and earlier versions, and were found on 2026-12-31. Both change a `mut` pattern variable over a value made on the spot:

- Passed by `ref`, as in `switch (Make()) { case mut P v: Replace(ref v); break; }`: the old object was freed twice, and the new one never.
- Assigned while it is borrowed, as in `if (Make() is mut List<int> v) { in List<int> r = in v; v = [2]; Console.WriteLine(r.Count); }`: `r` read the freed list.

One is fixed in 0.0.134. It is in 0.0.133 and earlier versions, and was found on 2026-12-31: a borrow set to a variable of a `try` block could be read after an exception left the block, as in `try { int inner = 42; r = in inner; Boom(); r = in outer; } catch (Exception e) { }` with a use of `r` below it. The variable was gone by then, so the program read a dead place on the stack. A `finally` and a `defer` had the same hole.

Two are fixed in 0.0.133. Both are in 0.0.132 and earlier versions, and were found on 2026-12-31:

- A pattern variable over a value made on the spot, as in `if (Make() is mut var q) { q.s = "b" + 2; }` where `q` is a struct with a string: the old text was freed twice. With a `RefCell` in the struct, `if (Make() is var q) { q.c.Replace("b" + 2); }` did the same.
- `var q` over an optional took a copy, also when the value holds a cell, as in `if (o is var q) { if (q is P p) p.c.Replace("text" + 2); }` where `P` has a `RefCell<string>` field: the old text was freed twice. The same happened with `case var q` and with a `var` part of a tuple.

One is fixed in 0.0.132. It is in 0.0.131 and earlier, and was found on 2026-12-31: a method that is not `mut`, a getter or an `in` parameter could write through a `Span<T>` it reaches, as in `public void Reset() { s[0] = [7]; }` where `s` is a field of a `ref struct`. The caller could still borrow the element that this freed. The method has to be `mut` now. The same version refuses a change of an object inside a `ref` that a condition chose, `ref (b ? p : q).L`, while a part of the object is borrowed.

Two that need `unsafe` are fixed in 0.0.135, both in 0.0.134 and earlier versions:

- A `ref` to a whole `static mut` that a variable keeps did not protect what the static holds, so a call that replaces the static could free what was still read through that `ref`.
- A constructor, a lambda given to a library method, `ToString` in an interpolated string or a `Dispose` could replace a static that was still borrowed.

One limit inside `unsafe` stays: a function that is lent what a `static mut` holds may replace that static and free it. The author of the `unsafe` block vouches that this does not happen (guide, Ownership, "Statics").

Five are fixed in 0.0.131. All five are in 0.0.130, and all five change an object through a second name while a part of it is borrowed. The change is refused now when it goes through:

- the variable of a plain `foreach`, as in `foreach (var d in l) { in List<int> f = in l[0].Xs; d.Reset(); }`;
- a pattern variable, as in `if (p is C q) { in List<int> f = in p.Xs; q.Reset(); }`;
- `!`, as in `d!.Reset()` where `d` is a borrow;
- a cast, as in `((C)o).Reset()`;
- the variable of a `foreach` over what a call returns as `in`, as in `foreach (var q in Same(in l)) { q.L = []; }`.

Eight are fixed in 0.0.130. All eight are in 0.0.129, found on 2026-12-29 by ordinary test programs and an audit:

- A borrow of a pattern variable of a class, a list or an array that outlived it: `if (n is mut Node x) return ref x;`.
- A method of a class called on a borrow chosen in the same expression: `(c ? ref x : ref y).Mark()`.
- An element of a collection lent with `ref`, or used as the receiver of a method, while a later argument of the same call changed it: `Take(ref l[0], Next(ref l[0]))`. With numbers the change was lost instead.
- A lambda or a local function that changed a captured variable through a pattern variable, a `switch`, a choice, `a!`, `a?.` or a cast, while a part of that variable was borrowed.
- A temporary lent to a method called with `?.` that returned a borrow of it: `if (p?.Pick(in Make()) is { } q)`.
- A view of `params Span<T>` arguments that was kept after the call.
- A write through a read-only borrow that is optional: `o!.P = null;` where `o` is an `(in Node)?`.
- A write through a read-only borrow that a call returns: `One(in w).P = null;`.

Audits of 0.0.123 and 0.0.124 found the holes below on 2026-12-27 and 2026-12-28, so use the newest version.

Six are fixed in 0.0.125. All six are in 0.0.124 and earlier versions too:

- A borrow of an argument that was converted for the call, as in `in long G(in int s) => in F(in s);` with `in long F(in long a) => in a;`, pointed to a copy that was gone; the same for a value that became a union. It is refused now.
- A borrow of a default argument, as in `in string G(in string z) => in F();` with `in string F(in string a = "dd") => in a;`, pointed to a copy that was gone.
- A borrow that a method or a getter of a struct returns, when it was called on a part of an optional, on a choice or on the result of another call, as in `in h.Data.Value.Name()` or `in F(in h.Data).Name()`, pointed to a copy that was gone.
- A write to a part of a struct that a call returns as `ref`, as in `F(ref a).N = 7;` with `ref S F(ref S a) => ref a;`, changed a copy: the change was lost, and when the part was a string or an object, it was freed twice.
- A borrow of a part of what a pattern or a `switch` found in the result of a call that returns a borrow, in a part of an optional or in a property, as in `if (F(in u) is Item s) return in s.Name;`, pointed to a copy that was gone. So did a borrow of a pattern variable or a `foreach` variable of type `T` in a generic function.
- A `switch` on a value inside a `RefCell`, as in `switch (c.Borrow()[0])`, read text that was freed when a `when` changed the cell and a later label was tested.

Five are fixed in 0.0.124:

- An owned part taken directly out of the result of a call, as in `Item w = Make().Item1;`, was freed twice.
- A variable declared as a union and set from a class object in a collection, as in `U u = items[0];`, was read as the wrong type. It is refused now.
- An optional borrow that was tested and then copied into a variable of its own, as in `if (b != null) { Node k = b; }`, took the object away from its owner. It is refused now.
- A borrow of a tested optional that holds a value, as in `if (n != null) { in int b = in n; }`, read or wrote the wrong bytes.
- A borrow that a function returned of its own parameter, when it got it through another such function, as in `return in F(in a);`, could point to a variable that was gone.

One is fixed in 0.0.123: a string or a shared object that became a union inside an arm of `?:` or of a `switch` expression was freed once too often. A new way to break any of them, and any other hole, is worth a report.

Any other bug, such as a wrong error message or a correct program that is refused, goes to [Issues](https://github.com/archmageio/nz-lang/issues).

## How to report

Report it in private, not in a public issue: [open a private report on GitHub](https://github.com/archmageio/nz-lang/security/advisories/new). If you cannot use GitHub, write to mdhimasarista@gmail.com.

Please include:

- the version, as `nzc --version` prints it;
- the smallest program that shows the problem;
- your system: the operating system and the processor;
- what happened, and what you expected.

## Which versions get fixes

Only the newest 0.0.x version. A fix comes in the next version; older versions are not changed.
