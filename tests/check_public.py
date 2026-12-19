#!/usr/bin/env python3
"""公开前自检：防止误提交个人数据、凭据、真实家庭地址。

这不是安全保证，只是一道防手滑的闸门。运行：
    python3 tests/check_public.py
"""
import ast
import pathlib
import re
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parents[1]
files = subprocess.check_output(['git', 'ls-files'], cwd=root, text=True).splitlines()
if not files:
    raise SystemExit('没有已跟踪文件：先 git add')

PRIVATE_PATTERNS = [
    (r'-----BEGIN (?:OPENSSH |RSA |EC |ENCRYPTED )?PRIVATE KEY-----', '私钥'),
    (r'gh[pousr]_[A-Za-z0-9]{20,}', 'GitHub token'),
    (r'github_pat_[A-Za-z0-9_]{30,}', 'GitHub PAT'),
    (r'\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}', 'JWT'),
    (r'\b(?:serviceToken|passToken|cookie|password)\s*[:=]\s*["\'][^"\'\s]{8,}["\']', '疑似口令'),
    (r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', None),  # 见下方白名单
]

# 允许出现的 IPv4：回环、通配、文档保留段、Docker 默认网段
ALLOWED_IPV4 = {
    '0.0.0.0', '127.0.0.1', '255.255.255.255',
    # 上游 server.py 用 8.8.8.8 探测本机出口网卡 IP，属公开代码内容
    '8.8.8.8',
    # Docker 常见网关，文档演示用
    '172.17.0.1', '172.30.0.1',
}

# 允许出现的私钥标记：上游 airplay/server.py 里的 AirPort 协议公钥常量
ALLOWED_KEY_MARKERS = {'files/server.py'}

BANNED_PARTS = {'data', '.build', '__pycache__'}
BANNED_NAMES = {'.env', '.mi.token', 'enc.key', 'secret.key'}
BANNED_SUFFIX = {'.db', '.log', '.tar', '.gz', '.zip', '.pem', '.key'}

failed = []

for name in files:
    path = pathlib.PurePosixPath(name)
    if any(p in BANNED_PARTS for p in path.parts):
        failed.append('%s: 禁入目录' % name)
        continue
    if path.name in BANNED_NAMES:
        failed.append('%s: 禁入文件名' % name)
        continue
    if path.suffix in BANNED_SUFFIX:
        failed.append('%s: 禁入扩展名' % name)
        continue

    full = root / name
    if not full.is_file():
        continue
    try:
        content = full.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        continue

    for pattern, label in PRIVATE_PATTERNS:
        if label == '私钥' and name in ALLOWED_KEY_MARKERS:
            continue
        if label is None:
            for m in re.finditer(pattern, content):
                ip = m.group(0)
                octets = [int(x) for x in ip.split('.')]
                if any(o > 255 for o in octets):
                    continue
                if ip in ALLOWED_IPV4:
                    continue
                # 只允许出现在明确说明「示例」的行里
                line = content[:m.start()].rsplit('\n', 1)[-1] + content[m.end():].split('\n', 1)[0]
                if any(k in line for k in ('示例', '例如', 'example', '示例值')):
                    continue
                failed.append('%s: 真实 IP 地址 %s' % (name, ip))
        elif re.search(pattern, content):
            failed.append('%s: 疑似%s' % (name, label))

    if name.endswith('.py'):
        try:
            ast.parse(content)
        except SyntaxError as exc:
            failed.append('%s: Python 语法错误 %s' % (name, exc))

if failed:
    print('自检未通过：')
    for f in failed:
        print('  -', f)
    sys.exit(1)

print('公开前自检通过：%d 个跟踪文件' % len(files))
