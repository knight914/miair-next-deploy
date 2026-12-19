"""构建期第一关：确认基础镜像的上游文件与已知 0.11.1 一致。"""
import hashlib
import pathlib
import sys

FILES = [
    ('/app/backend/app/engine/airplay/server.py', 1),
    ('/app/backend/app/engine/speaker.py', 2),
    ('/app/backend/app/engine/airplay/speaker_airplay.py', 3),
]

failed = []
for path, idx in FILES:
    expected = sys.argv[idx]
    p = pathlib.Path(path)
    if not p.is_file():
        failed.append('%s: 文件不存在（基础镜像版本不对？）' % path)
        continue
    actual = hashlib.sha256(p.read_bytes()).hexdigest()
    if actual != expected:
        failed.append('%s\n  期望 %s\n  实际 %s' % (path, expected, actual))
    else:
        print('before OK  %s' % path)

if failed:
    print('\n基础镜像内容与预期的 0.11.1 不符：')
    print('\n'.join(failed))
    print('\n请确认 BASE_IMAGE=mrdeer1997/miair-next:0.11.1，'
          '或按 docs/patches.md 重新生成补丁文件。')
    sys.exit(1)
