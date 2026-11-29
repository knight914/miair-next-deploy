#!/usr/bin/env python3
import ast, hashlib, json, pathlib, sys
root = pathlib.Path(__file__).resolve().parents[1]
phase = sys.argv[1]
assert phase in ('before', 'after')
manifest = json.loads((root / 'patches/manifest.json').read_text())
for name, hashes in manifest.items():
    content = (root / '.build/upstream' / name).read_bytes()
    if hashlib.sha256(content).hexdigest() != hashes[phase]:
        raise SystemExit('Hash mismatch: ' + name)
    ast.parse(content)
print('Verified', phase, len(manifest), 'files; SHA256 + Python syntax OK')
