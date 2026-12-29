# Security

NZ is experimental and not meant for production. Reports of security problems are still welcome.

## What counts

- A program without `unsafe` that `nzc` accepts and that corrupts memory when it runs: it reads or writes freed memory, or memory outside a value.
- A source file that crashes `nzc`, or makes `nzc` run code while it checks or builds the file.
- A fault in the runtime library that a program without `unsafe` can reach, such as an overflow in the string, file or network functions.

Twelve memory holes outside `unsafe` are known in nzc 0.0.129, found on 2026-12-29 by ordinary test programs and an audit. `nzc check` accepts all twelve. They are not fixed in a released version yet. Until then, avoid these forms:

- A borrow of a pattern variable of a class, a list or an array that outlives it: `if (n is mut Node x) return ref x;`, a `ref` local of `x`, or `return in x;` after `x` was assigned a new value. Use the members of `x`, or borrow the place that was tested.
- A method of a class called on a borrow chosen in the same expression: `(c ? ref x : ref y).Mark()`. Give the borrow a name first, `ref Node r = c ? ref x : ref y;`, and call the method on `r`.
- An element of a list, a dictionary or a table lent with `ref`, or used as the receiver of a method, while a later argument of the same call changes that element: `Take(ref l[0], Next(ref l[0]))`, `d[1].Go(d[1].Next())`. With numbers the change is lost instead. Compute the argument in a statement of its own first.
- A lambda or a local function that changes a captured variable through a pattern variable, a `switch`, a choice, `a!`, `a?.` or a cast, as in `() => { if (a is mut C q) { q.L = []; } }`, called while a part of that variable is borrowed. Do not keep a borrow of the variable across the call.
- A temporary lent to a method called with `?.` that returns a borrow of it: `if (p?.Pick(in Make()) is { } q)`. Give the value a name first, `List<int> made = Make();`, and pass `in made`.
- An object changed through a second name while a part of it is borrowed. Four forms do this: the variable of a plain `foreach`, as in `foreach (var d in l) { in List<int> f = in l[0].Xs; d.Reset(); }`; a pattern variable, as in `if (p is C q) { in List<int> f = in p.Xs; q.Reset(); }`; a change through `!`, as in `d!.Reset()` where `d` is a borrow; and a change through a cast, as in `((C)o).Reset()`. Do not use a borrow of a part of the object after such a call.
- A view of `params Span<T>` arguments that is kept after the call: `Span<int> Keep(params Span<int> q) => q;` with `var w = Keep(11, 12);`. Give the function an array of your own.
- A write through a read-only borrow that is optional, `o!.P = null;` where `o` is an `(in Node)?`, or that a call returns, `One(in w).P = null;`, while a part of the object is borrowed. Write through the owner.

There may be more holes: each search so far found some. Audits of 0.0.123 and 0.0.124 found the holes below on 2026-12-27 and 2026-12-28, so use 0.0.125 or a later version.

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
