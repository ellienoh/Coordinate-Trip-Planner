"""Check Alembic / Flask-Migrate migration files for loops, missing parents, and multiple heads.

Run from your project root (the folder containing migrations/):
    py check_migrations.py
Or point it at a different versions folder:
    py check_migrations.py path/to/migrations/versions
"""
import pathlib
import re
import sys

versions_dir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "migrations/versions")
if not versions_dir.is_dir():
    sys.exit(f"Can't find {versions_dir} - run this from your project root or pass the path.")

REV_RE = re.compile(r"^revision(?:\s*:\s*[^=]+)?\s*=\s*['\"](\w+)['\"]", re.M)
DOWN_RE = re.compile(r"^down_revision(?:\s*:\s*[^=]+)?\s*=\s*(.+)$", re.M)

revs = {}  # revision -> (list of down_revisions, filename)
for f in sorted(versions_dir.glob("*.py")):
    text = f.read_text(encoding="utf-8")
    rev = REV_RE.search(text)
    if not rev:
        continue
    down = DOWN_RE.search(text)
    downs = re.findall(r"['\"](\w+)['\"]", down.group(1)) if down else []
    if rev.group(1) in revs:
        print(f"DUPLICATE revision id {rev.group(1)} in {f.name} and {revs[rev.group(1)][1]}")
    revs[rev.group(1)] = (downs, f.name)

print(f"Found {len(revs)} migrations in {versions_dir}\n")
for rev, (downs, fname) in revs.items():
    print(f"  {rev}  <-  {', '.join(downs) or 'None (base)'}   [{fname}]")

problems = False

# Missing parents
for rev, (downs, fname) in revs.items():
    for d in downs:
        if d not in revs:
            problems = True
            print(f"\nMISSING: {fname} points to {d}, which doesn't exist")

# Loops (iterative DFS with colors)
WHITE, GRAY, BLACK = 0, 1, 2
color = {r: WHITE for r in revs}
for start in revs:
    if color[start] != WHITE:
        continue
    stack = [(start, iter(revs[start][0]))]
    path = [start]
    color[start] = GRAY
    while stack:
        node, children = stack[-1]
        child = next(children, None)
        if child is None:
            color[node] = BLACK
            stack.pop()
            path.pop()
        elif child in revs and color[child] == GRAY:
            problems = True
            loop = path[path.index(child):] + [child]
            print("\nLOOP: " + " -> ".join(f"{r} ({revs[r][1]})" for r in loop))
        elif child in revs and color[child] == WHITE:
            color[child] = GRAY
            path.append(child)
            stack.append((child, iter(revs[child][0])))

# Heads and bases
pointed_to = {d for downs, _ in revs.values() for d in downs}
heads = [r for r in revs if r not in pointed_to]
bases = [r for r, (downs, _) in revs.items() if not downs]
print(f"\nHeads: {', '.join(heads) or 'NONE (everything is pointed to - that means a loop)'}")
print(f"Bases: {', '.join(bases) or 'NONE (nothing has down_revision = None)'}")
if len(heads) > 1:
    print("-> Multiple heads: fix any loop first, then run  flask db merge heads -m \"merge heads\"")

print("\nNo loops or missing revisions found." if not problems else "")