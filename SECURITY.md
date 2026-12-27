# Security

NZ is experimental and not meant for production. Reports of security problems are still welcome.

## What counts

- A program without `unsafe` that `nzc` accepts and that corrupts memory when it runs: it reads or writes freed memory, or memory outside a value.
- A source file that crashes `nzc`, or makes `nzc` run code while it checks or builds the file.
- A fault in the runtime library that a program without `unsafe` can reach, such as an overflow in the string, file or network functions.

Four memory holes outside `unsafe` are known in nzc 0.0.124 and 0.0.123, found on 2026-12-27 by an audit, and being fixed. In the first three, a borrow that a function returns points to a copy that is gone, so the program reads wrong bytes or crashes. Until they are fixed, return the value instead of a borrow in these cases:

- A borrow of an argument that was converted for the call, as in `in long G(in int s) => in F(in s);` with `in long F(in long a) => in a;`; the same for a value that became a union.
- A borrow of a default argument, as in `in string G(in string z) => in F();` with `in string F(in string a = "dd") => in a;`.
- A borrow that a method or a getter of a struct returns, when it is called on a part of an optional, on a choice or on the result of another call, as in `in h.Data.Value.Name()` or `in F(in h.Data).Name()`.

In the fourth, a write to a part of a struct that a call returns as `ref` changes a copy, as in `F(ref a).N = 7;` with `ref S F(ref S a) => ref a;`: the change is lost, and when the part is a string or an object, it is freed twice. Until this is fixed, keep the borrow in a variable first: `ref S r = ref F(ref a); r.N = 7;`.

Five others, found on the same day in 0.0.123 and earlier, are fixed in 0.0.124, so use that version or a later one:

- An owned part (a class object, a list, a union) taken directly out of the result of a call, as in `Item w = Make().Item1;`, was freed too early and twice.
- A variable declared as a union and set from a class object in a list, an array or a dictionary, as in `U u = items[0];`, was read as the wrong type. It is refused now.
- An optional borrow that was tested and then copied into a variable of its own, as in `if (b != null) { Node k = b; }` with an `(in Node)? b`, took the object away from its owner, and it was freed twice. It is refused now.
- A borrow of a tested optional that holds a value, as in `if (n != null) { in int b = in n; }` with an `int? n` or a `string? n`, read or wrote the wrong bytes.
- A borrow that a function returns of its own parameter, when it got it through another such function, as in `in string H(in string a) { return in F(in a); }`, could point to a variable that was gone; the same for `ref int r = ref F(ref list[0]);`, where a write was lost.

Another one, found on the same day, is fixed in 0.0.123: a string or a shared object that became a union inside an arm of `?:` or of a `switch` expression was freed once too often. A new way to break any of them, and any other hole, is worth a report.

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
