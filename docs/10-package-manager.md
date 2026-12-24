# 10. Package manager

> NZ is still in development and is not stable. Anything in this documentation can change.

## 10.1 Packages and dependencies

A project (a folder with a `Package.nz`, see [20.1](20-module-system-and-visibility.md#projects-and-packagenz)) can use the packages of other projects. Each one it needs is a **dependency**, listed in its `Package.nz`. `nzc` fetches the dependencies, pins what it fetched in a lock file, `Package.lock`, and keeps their files in a store that every project on the machine shares.

### Dependencies in `Package.nz`

A dependency is an object initializer of the library type `PackageDependency`, as the manifest is one of `PackageManifest`. It has a `Name` and exactly one source:

```nz output=""
PackageManifest manifest = new PackageManifest {
    Name = "app",
    Source = "src",
    Dependencies = [
        new PackageDependency {
            Name = "json",
            Git = "https://example.com/json.git",
            Tag = "v1.2.0"
        },
        new PackageDependency { Name = "util", Path = "../util" },
    ],
};
```

| Source | Members | Meaning |
|---|---|---|
| git | `Git` and `Tag`, or `Git` and `Commit` | a git repository (a URL, or a folder of this machine), at a tag or at a full commit hash (40 hex digits) |
| folder | `Path` | a folder of this machine, relative to the folder of the `Package.nz` that names it |
| archive | `Url` and `Hash` | a tar archive (plain, gzip, xz or zstd) at an `https://` URL, with the BLAKE3 hash of its bytes (64 hex digits) |

`Name` is a package name (a letter or `_`, then letters, digits or `_`; not `std`, `main` or `c`), and it must be the `Name` the dependency gives itself in its own `Package.nz`. Every value is a string literal, as everywhere in the manifest; a dependency written another way is an error that shows the form above.

An archive URL may also be `file:///` with an absolute path, or `http://` to this machine only (`127.0.0.1`, `localhost`, `[::1]`); any other `http://` URL is refused.

### Importing a dependency

A dependency brings in the package of its own name and every package below it: its source folder is the package `json`, and a folder `lex` there is the package `json.lex`. The files of a dependency declare these names (`package json;`, `package json.lex;`), and the project imports them as any package:

```text
import json.Reader;
import json.lex.Token;
```

The usual rules hold across packages: what is not public in `json` stays out of reach (see [20.3](20-module-system-and-visibility.md#203-access-modifiers)), and scripts, files without a `package` line, belong to no package. A package may import only its own packages and those of its **direct** dependencies. When `json` depends on `text` and the project does not, the project's `import text.Utf8;` is an error:

```text
error[NZ3055]: `text` is not a dependency of `app`, so `text` cannot be imported here
...
  = help: add `text` to `Dependencies` in the `Package.nz` of `app`
```

An import of a package that is neither a folder of the project nor a dependency says how to add one: ``package `json` not found: no folder `.../src/json`; a package of another project is added to `Dependencies` in `Package.nz` with `nzc add` ``.

### `Package.lock`

`nzc` writes `Package.lock` next to `Package.nz`. It records each package of the whole graph, direct or not: its source, what `Package.nz` asked for, the commit a git tag gave, a BLAKE3 hash of its files, and the packages it depends on:

```text
# Package.lock: the exact source of every dependency, written by nzc. Do not edit it.
lock 1

package json
git https://example.com/json.git
tag v1.2.0
commit 4f2a9c0e5b7d1a3f6e8c2b4d9a1f3e5c7b9d2a4f
content 9c1e5a7b3d2f4e6a8c0b1d3f5e7a9c2b4d6f8e0a1c3b5d7f9e2a4c6b8d0f1e3a
requires text

package util
path ../util
```

The same graph always gives the same bytes: packages sorted by name, the lines of each in a fixed order. Commit the lock with the project, so every build of it uses the same files.

`nzc check`, `build`, `run` and `test` of a project read the lock. Without one, they resolve the graph and write it. With one, the graph must match it: a dependency added, changed or taken out of `Package.nz` is an error until `nzc fetch` updates the lock:

```text
nzc: `Package.lock` does not match `Package.nz`: it has no entry for `json` as git `https://example.com/json.git` tag `v1.3.0`; run `nzc fetch` to update the lock
```

A git tag keeps the commit the lock pins, even when the tag later names another commit; `nzc update` reads it anew. A folder dependency is read as it is at each build, so its files are not hashed.

### The store

Fetched packages are kept in `pkg/<content hash>/` under the build cache folder (`NZ_CACHE_DIR`, else `$XDG_CACHE_HOME/nzc`, else `~/.cache/nzc`). The folder is named by the hash of its files, so two projects that use the same files share one copy. Every build checks that the files of each package still give the hash the lock has, and refuses them when they do not:

```text
nzc: hash mismatch for `json`: the store folder `.../pkg/9c1e...` no longer matches `Package.lock` (...); run `nzc fetch` to fetch it again
```

Once the lock and the store hold every package, a build needs no network: `--offline` (on `check`, `build`, `run` and `test`) makes that sure, and a package the store lacks is then an error.

### Commands

| Command | What it does |
|---|---|
| `nzc add <url\|folder> [--tag t\|--commit c\|--hash h]` | adds a dependency to `Package.nz`, under the name the package gives itself, and fetches |
| `nzc remove <name>` | takes a dependency out of `Package.nz` and `Package.lock` |
| `nzc fetch` | fetches what changed in `Package.nz`, keeps every other pin of the lock, writes the lock |
| `nzc update [name...]` | resolves the named dependencies (all when none is named) again, so a tag is read anew |
| `nzc tree` | prints the graph the lock records |

Each works on the project in the current folder, or in the folder `-C folder` names. For `nzc add`, an archive URL without `--hash` is downloaded and the hash of its bytes is written to `Package.nz`; a git URL without `--tag` or `--commit` is pinned to the commit its default branch names now; a folder that holds a `Package.nz` is a folder dependency.

```text
$ nzc add https://example.com/json.git --tag v1.2.0
nzc: fetching `json` from https://example.com/json.git
1 package in Package.lock
added `json`: git `https://example.com/json.git` tag `v1.2.0`
$ nzc tree
app
  json: git `https://example.com/json.git` tag `v1.2.0`, commit 4f2a9c0e5b7d
```

### Versions must agree

Each package of the graph is one package per name. Two packages that ask for the same name must ask for the same source and the same tag, commit or hash; anything else is an error that names both:

```text
nzc: `text` is asked for in two ways: `json` asks for git `https://example.com/text.git` tag `v1`, `http` for git `https://example.com/text.git` tag `v2`; every package asking for `text` must name the same source and the same tag, commit or hash
```

There are no version ranges and no choice of the newest: the fix is to make the two agree. Packages that depend on each other in a circle are an error too (``dependency cycle: `a` requires `b` requires `a`; packages cannot depend on each other in a circle``), and so is a package fetched from git or an archive that names a folder of this machine with `Path`.

### What fetching does, and does not do

- **No code runs.** A package has no build scripts and nothing runs when it is fetched. `git` reads a bare copy of the repository and the files of one commit, so no hook of the package runs. Files are written without the executable bit.
- **Paths stay inside.** An archive entry with an absolute path, a drive, `\` or `..`, an entry below a link, a name written twice, a hard link or a device refuses the whole archive. A link must point inside the package, both as written and as the file system resolves it.
- **Hashes are checked.** The bytes of an archive must give its `Hash`; the files of every fetched package must give the content hash of the lock.
- **Sizes are bounded.** An archive may hold 512 MiB at most, and unpack to at most 1 GiB in 100 000 entries.

### Not supported yet

- A registry of packages: a dependency names its source.
- Version ranges.
- The `CInclude` folders of a dependency (only the project's own are read).
- `nzc check proj/src` and the compiler API load a folder without its manifest, so without its dependencies (as in [20.1](20-module-system-and-visibility.md#projects-and-packagenz)).

Previous: [9. Domain-specific languages](09-domain-specific-languages.md#9-domain-specific-languages) · [Contents](README.md) · Next: [11. Testing and debugging](11-testing-and-debugging.md#11-testing-and-debugging)
