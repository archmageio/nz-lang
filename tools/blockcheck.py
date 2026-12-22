#!/usr/bin/env python3
"""Check every ```nz block of the NZ guide with nzc, as its info string marks it.

Usage: blockcheck.py <nzc> <docs-dir> <work-dir> [file-filter]
Example, from the root of the guide: tools/blockcheck.py nzc docs /tmp/blockcheck
Each failing block is printed as FAIL <file>:<line> <reason>, the line of its opening fence; the
last line is "passed N of M". An info string may go on over several lines while a quoted value
is open (output="line one
line two
").
The work folder holds the block being checked and the nzc cache; it may be removed afterwards.
Marks: fragment (wrapped in Main), error="text" (check or build fails with text),
warning="text" (accepted with that warning), output="text" (run, exact stdout),
stdout/stderr/exit (run and compare), plain (check passes with no diagnostic).
"""
import os, re, subprocess, sys, pathlib

if len(sys.argv) not in (4, 5):
    sys.exit("usage: blockcheck.py <nzc> <docs-dir> <work-dir> [file-filter]")

NZC, DOCS, WORK = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
FILTER = sys.argv[4] if len(sys.argv) > 4 else ""
ENV = dict(os.environ, NZ_CACHE_DIR=str(WORK / "cache"), NZ_JOBS="1")
FENCE = re.compile(r"^(`{3,}|~{3,})(nz)(\s.*)?$")
ATTR = re.compile(r'(\w+)(?:="((?:[^"\\]|\\.)*)")?')
HEADER = "package main;\n\nimport std.io.Console;\nimport std.collections.List;\n\n"


def unescape(s):
    # The escapes of an attribute value: \n, \t, \", \\ and the rest of the string escapes;
    # other characters, any code point, stay as written.
    return re.sub(r'\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|[\x00-\x7f])',
                  lambda m: m.group(0).encode("ascii").decode("unicode_escape"), s)


def open_quote(info):
    # Whether `info` ends inside a quoted value: an odd count of `"` once escapes are left out.
    return len(re.sub(r'\\.', '', info).split('"')) % 2 == 0


def blocks(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    i = joined = 0
    while i < len(lines):
        m = FENCE.match(lines[i])
        # The line of the fence in the file: the lines joined before it were removed from `lines`.
        fence_line = i + 1 + joined
        # An info string whose quoted value holds a line break goes on over the next lines: they
        # are joined to it with the escape `\n`, which `unescape` turns back into a line break.
        while m and open_quote(m.group(0)) and i + 1 < len(lines):
            lines[i] = lines[i] + "\\n" + lines[i + 1]
            del lines[i + 1]
            joined += 1
            m = FENCE.match(lines[i])
        if m:
            fence, start, body = m.group(1), fence_line, []
            i += 1
            while i < len(lines) and not (lines[i].startswith(fence[0] * len(fence)) and lines[i].rstrip().strip(fence[0]) == ""):
                body.append(lines[i])
                i += 1
            attrs = {k: unescape(v) for k, v in ATTR.findall(m.group(3) or "")}
            yield start, attrs, "\n".join(body) + "\n"
        i += 1


def program(attrs, body):
    if "fragment" not in attrs:
        return body
    # Not indented: a raw string in the block keeps its lines as written.
    return HEADER + "void Main(string[] args) {\n" + body + "}\n"


def nzc(*args, timeout=180):
    p = subprocess.run([NZC, *args], capture_output=True, text=True, env=ENV, timeout=timeout,
                       stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout, p.stderr


def judge(attrs, src):
    f = WORK / "main.nz"
    f.write_text(src, encoding="utf-8")
    if "error" in attrs:
        rc, out, err = nzc("check", str(f))
        if rc == 0:
            rc, out, err = nzc("build", str(f))
        if rc == 0:
            return "expected error, accepted"
        return None if attrs["error"] in out + err else "other error: " + (out + err).strip().split("\n")[0][:200]
    rc, out, err = nzc("check", str(f))
    if rc != 0:
        return "check failed: " + (out + err).strip().split("\n")[0][:200]
    if "warning" in attrs:
        if attrs["warning"] not in out + err:
            return "warning missing: " + (out + err).strip()[:200]
    run_keys = {"output", "stdout", "stderr", "exit"}
    if not run_keys & attrs.keys():
        if "warning" not in attrs and (out + err).strip() not in ("", "ok"):
            return "unexpected diagnostic: " + (out + err).strip().split("\n")[0][:200]
        return None
    rc, out, err = nzc("run", str(f), timeout=300)
    want_out = attrs.get("output", attrs.get("stdout"))
    if want_out is not None and out != want_out:
        return "stdout %r != %r" % (out[:200], want_out[:200])
    if "stderr" in attrs and attrs["stderr"] not in err:
        return "stderr %r lacks %r" % (err[:200], attrs["stderr"])
    want_rc = int(attrs["exit"]) if "exit" in attrs else (None if "stderr" in attrs else 0)
    if want_rc is not None and rc != want_rc:
        return "exit %d != %d (%s)" % (rc, want_rc, err.strip()[:200])
    return None


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    total = passed = 0
    for path in sorted(DOCS.rglob("*.md")):
        if FILTER and FILTER not in str(path):
            continue
        for line, attrs, body in blocks(path):
            total += 1
            try:
                why = judge(attrs, program(attrs, body))
            except subprocess.TimeoutExpired:
                why = "timeout"
            except (OSError, UnicodeError) as e:
                why = "error: %s" % e
            if why is None:
                passed += 1
            else:
                print("FAIL %s:%d %s" % (path.relative_to(DOCS), line, why), flush=True)
    print("passed %d of %d" % (passed, total))


if __name__ == "__main__":
    main()
