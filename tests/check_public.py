#!/usr/bin/env python3
"""Conservative accidental-disclosure check; not a security guarantee."""
import ast
import pathlib
import re
import subprocess

root = pathlib.Path(__file__).resolve().parents[1]
files = subprocess.check_output(['git', 'ls-files'], cwd=root, text=True).splitlines()
assert files, 'Initialize and stage the public files first'
patterns = [
    r'-----BEGIN (?:OPENSSH |RSA |EC |ENCRYPTED )?PRIVATE KEY-----',
    r'gh[pousr]_[A-Za-z0-9]{20,}',
    r'github_pat_[A-Za-z0-9_]{30,}',
    r'\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}',
    r'\b(?:192\.168\.|10\.[0-9]+\.|172\.(?:1[6-9]|2[0-9]|3[01])\.|100\.(?:6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\.)[0-9]+\.[0-9]+\b',
    r'\b(?:serviceToken|passToken|cookie|password)\s*[:=]\s*[\"\'][^\"\'\s]{8,}[\"\']',
]
for name in files:
    path = pathlib.PurePosixPath(name)
    assert not any(p in ('data', '.build', '__pycache__') for p in path.parts), name
    assert path.name not in ('.env', '.mi.token', 'enc.key', 'secret.key'), name
    assert path.suffix not in ('.db', '.log', '.tar', '.gz', '.zip', '.pem'), name
    content = (root / name).read_text()
    for pattern in patterns:
        if re.search(pattern, content):
            raise SystemExit('Potential private content in: ' + name)
    if name.endswith('.py'):
        ast.parse(content)
print('Public-file checks passed:', len(files), 'tracked text files')
