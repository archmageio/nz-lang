# Security

NZ is experimental and not meant for production. Reports of security problems are still welcome.

## What counts

- A program without `unsafe` that `nzc` accepts and that corrupts memory when it runs: it reads or writes freed memory, or memory outside a value.
- A source file that crashes `nzc`, or makes `nzc` run code while it checks or builds the file.
- A fault in the runtime library that a program without `unsafe` can reach, such as an overflow in the string, file or network functions.

One memory hole outside `unsafe` is known in nzc 0.0.122 and earlier, found on 2026-12-27 and being fixed:

- A string, `Shared<T>`, `Arc<T>` or `WeakReference<T>` that becomes a union inside an arm of `?:` or of a `switch` expression, as in `Word w = known ? text : 0;`, is freed once too often. Until this is fixed, assign it in an `if` statement instead.

Three others that an audit found on the same day are fixed in 0.0.122: a task that kept a borrowing lambda, a `ToString()` or `Equals` that changed a cell being read, and `!` on an optional borrow. No audit has looked at these fixes yet. Reports of other holes are welcome.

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
