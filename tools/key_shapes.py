"""Which shapes does one key take in dumped responses? The control sample of a diagnosis, counted.

    python3 tools/key_shapes.py cashtag_attachments recordings/cashtag_2026-11-22/*.json
Looks at every object under <key> (the items, when the value is a list) in raw bodies or in a strict run's cache
files and prints how many have which set of keys, with the creation dates of the posts that carry them, then the type
of every key and its values where a key takes at most eight (in a small sample that can be an id or a name, so the
output stays out of anything public). A post that several dumps return is counted once.
"""
import collections, email.utils, json, sys

key, seen = sys.argv[1], set()
shapes, dates, types, values = collections.Counter(), collections.defaultdict(list), collections.Counter(), collections.defaultdict(collections.Counter)
holders = filled = 0

def walk(o):
    global holders, filled
    if isinstance(o, list):
        for v in o:
            walk(v)
    if not isinstance(o, dict):
        return
    if key in o and (o.get("rest_id"), key) not in seen:
        if o.get("rest_id"):
            seen.add((o["rest_id"], key))
        items = o[key] if isinstance(o[key], list) else [o[key]]
        created = o.get("legacy", {}).get("created_at")
        day = email.utils.parsedate_to_datetime(created).date().isoformat() if created else None
        holders += 1
        filled += bool(items)
        for it in items:
            shape = tuple(sorted(it)) if isinstance(it, dict) else type(it).__name__
            shapes[shape] += 1
            if day:
                dates[shape].append(day)
            for k, v in it.items() if isinstance(it, dict) else ():
                types[k, type(v).__name__] += 1
                values[k][json.dumps(v, ensure_ascii=False) if not isinstance(v, (dict, list)) else type(v).__name__] += 1
    for v in o.values():
        walk(v)

for f in sys.argv[2:]:
    d = json.load(open(f, encoding="utf-8"))
    walk(json.loads(d["raw"]) if isinstance(d, dict) and set(d) == {"raw", "type"} else d)
print(f"{len(sys.argv) - 2} files, {holders} objects with `{key}`, {filled} of them not empty, {sum(shapes.values())} items")
for shape, n in shapes.most_common():
    span = f"  posts of {min(dates[shape])} .. {max(dates[shape])}" if dates[shape] else ""
    print(f"{n:6d}  {list(shape) if isinstance(shape, tuple) else shape}{span}")
for (k, t), n in sorted(types.items()):
    print(f"  {k}: {t} x{n}" + (f"  {dict(values[k])}" if len(values[k]) <= 8 else f"  ({len(values[k])} values)"))
