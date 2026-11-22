"""Where did the operations go that an "Update Document" PR of TwitterInternalAPIDocument removes?

    python3 ../tools/tiad_chunks.py <dir>                 # from the TwitterInternalAPIDocument checkout
    python3 ../tools/tiad_chunks.py <dir> <old> <new>     # any two commits
Downloads into <dir>/old and <dir>/new every script that docs/json/ScriptLoadJson.json lists at the two commits (public
CDN, no account; default: the merge base with master and origin/develop) and reports, per build, the chunk ids the code
loads (`.e(id)`) that no listed file registers, and per operation that left docs/json/GraphQL.json: the listed files
that contain its name, and whether the modules that required its module in the old build are still required in the new
one although no listed file defines them (then the operation lives in a chunk the generator did not list).
"""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError
from urllib.request import urlopen

def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout.decode()

out = sys.argv[1]
NEW = sys.argv[3] if len(sys.argv) > 3 else "origin/develop"
OLD = sys.argv[2] if len(sys.argv) > 2 else git("merge-base", "origin/master", NEW).strip()
load = lambda ref, path: json.loads(git("show", f"{ref}:{path}"))

def fetch(url, path):
    if os.path.exists(path):
        return
    for attempt in range(4):  # the CDN answered 403 for 3 of 1105 files on 2026-11-22 and 200 on the next request
        try:
            with urlopen(url, timeout=60) as r:
                body = r.read()
            break
        except HTTPError:
            if attempt == 3:
                raise
            time.sleep(3)
    with open(path, "wb") as f:
        f.write(body)

REGISTER = re.compile(r"webpackChunk\w*\|\|=\[\]\)\.push\(\[\[([^\]]*)\]")
MODULE = re.compile(r"(?<=[{,])(\d{2,7})\((?:\w(?:,\w){0,2})?\)\{")
builds = {}
for tag, ref in (("old", OLD), ("new", NEW)):
    os.makedirs(f"{out}/{tag}", exist_ok=True)
    urls = sorted({u for k, u in load(ref, "docs/json/ScriptLoadJson.json").items() if not k.startswith("i18n")})
    with ThreadPoolExecutor(16) as pool:
        list(pool.map(lambda u: fetch(u, f"{out}/{tag}/{u.rsplit('/', 1)[1]}"), urls))
    text = {u.rsplit("/", 1)[1]: open(f"{out}/{tag}/{u.rsplit('/', 1)[1]}", encoding="utf-8", errors="replace").read() for u in urls}
    registered = {i.strip().strip('"') for t in text.values() for m in [REGISTER.search(t)] if m for i in m.group(1).split(",")}
    loaded = {i.strip('"') for t in text.values() for i in re.findall(r'\.e\((\d+|"[^"]+")\)', t)}
    defined, bodies = {}, []
    for name, t in text.items():
        heads = [(m.start(), m.group(1)) for m in MODULE.finditer(t)]
        for i, (start, n) in enumerate(heads):
            defined.setdefault(n, name)
            bodies.append((n, t[start:heads[i + 1][0] if i + 1 < len(heads) else len(t)]))
    builds[tag] = {"text": text, "defined": defined, "bodies": bodies}
    print(f"{tag} ({ref[:14]}): {len(text)} listed files, {len(registered)} chunk ids registered, {len(loaded)} loaded by the code, "
          f"{len(loaded - registered)} of them registered by no listed file; {len(defined)} modules defined")

requirers = lambda tag, n: {m for m, body in builds[tag]["bodies"] if re.search(rf"\b\w\({n}\)", body)}
names = lambda ref: {e["exports"]["operationName"]: e["n"] for e in load(ref, "docs/json/GraphQL.json")}
old, new = names(OLD), names(NEW)
gone = sorted(k for k in old if k not in new)
print(f"{len(gone)} operations left GraphQL.json")
moved = 0
for op in gone:
    files = {tag: [f for f, t in builds[tag]["text"].items() if f'"{op}"' in t] for tag in builds}
    line = f"  {op}: named in {len(files['old'])} old / {len(files['new'])} new listed files"
    if old[op]:
        parents = requirers("old", old[op]) - {old[op]}
        orphans = sorted(p for p in parents if p not in builds["new"]["defined"] and requirers("new", p))
        line += f"; module {old[op]} required in the old build by {sorted(parents)}"
        if orphans:
            moved += 1
            line += f", of which {orphans} are still required in the new build and defined in no listed file"
    print(line)
print(f"{moved} of {len(gone)} operations hang on a module the new build still requires from a file that is not listed")
