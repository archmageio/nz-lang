# Security

NZ is experimental and not meant for production. Reports of security problems are still welcome.

## What counts

- A program without `unsafe` that `nzc` accepts and that corrupts memory when it runs: it reads or writes freed memory, or memory outside a value.
- A source file that crashes `nzc`, or makes `nzc` run code while it checks or builds the file.
- A fault in the runtime library that a program without `unsafe` can reach, such as an overflow in the string, file or network functions.

Two memory holes outside `unsafe` are known in nzc 0.0.121 and earlier, found by an audit on 2026-12-27 and being fixed. Reports of other holes are welcome:

- A task can keep a lambda that borrows a local variable after that variable is gone. Until this is fixed, await such a call where it is made, or give it a `move` lambda.
- A string read out of a `RefCell<T>` can be freed too early when a later part of the same expression formats or compares a value whose own `ToString()` or `Equals` changes that cell. Until this is fixed, do not change a shared cell in those methods.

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
