# Security

NZ is experimental and not meant for production. Reports of security problems are still welcome.

## What counts

- A program without `unsafe` that `nzc` accepts and that corrupts memory when it runs: it reads or writes freed memory, or memory outside a value.
- A source file that crashes `nzc`, or makes `nzc` run code while it checks or builds the file.
- A fault in the runtime library that a program without `unsafe` can reach, such as an overflow in the string, file or network functions.

Five memory holes outside `unsafe` are known in nzc 0.0.123 and earlier, found on 2026-12-27 and being fixed:

- An owned part (a class object, a list, a union) taken directly out of the result of a call, as in `Item w = Make().Item1;`, is freed too early and twice. Until this is fixed, keep the result in a variable first (`var pair = Make(); Item w = pair.Item1;`) or take it apart with `var (w, k) = Make();`.
- A variable declared as a union and set from a class object in a list, an array or a dictionary, as in `U u = items[0];`, is read as the wrong type. Until this is fixed, do not convert an element to a union this way.
- An optional borrow that was tested and then copied into a variable of its own, as in `if (b != null) { Node k = b; }` with an `(in Node)? b`, takes the object away from its owner, and it is freed twice. Until this is fixed, use `b` directly or write `in Node k = in b;`.
- A borrow of a tested optional that holds a value, as in `if (n != null) { in int b = in n; }` with an `int? n` or a `string? n`, reads or writes the wrong bytes. Until this is fixed, copy the value (`int b = n;`) or pass it as an argument (`F(in n)`).
- A borrow that a function returns of its own parameter, when it gets it through another such function, as in `in string H(in string a) { return in F(in a); }`, can point to a variable that is gone; the same for `ref int r = ref F(ref list[0]);`, where a write is lost. Until this is fixed, return the value instead of a borrow, and do not keep a borrow that a call returns of a list element.

Another one, found on the same day, is fixed in 0.0.123: a string or a shared object that became a union inside an arm of `?:` or of a `switch` expression, as in `Word w = known ? text : 0;`, was freed once too often in 0.0.122 and earlier. Use the newest version. Reports of other holes are welcome.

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
