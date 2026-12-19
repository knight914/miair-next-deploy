#!/usr/bin/env python3
"""部署后自检：验证补丁真的在运行中的容器里。

用法：
    python3 scripts/check.py                 # 默认查 miair-next 容器
    python3 scripts/check.py <容器名>
    python3 scripts/check.py --port 8300     # 额外做 HTTP 健康检查

退出码 0 = 全部通过，1 = 有项目失败。
"""
import argparse
import hashlib
import json
import subprocess
import sys
import urllib.request

EXPECTED = {
    '/app/backend/app/engine/airplay/server.py':
        'c25d449b9de634984285650ef819e34c39dd86ab323c84b1833f48c3f3a638a6',
    '/app/backend/app/engine/speaker.py':
        '84db1a29bd8ed3ec8781f2f49c5c111a76b19fbd0252bcae2a73b95ba04f8592',
    '/app/backend/app/engine/airplay/speaker_airplay.py':
        '2c016c641a5db63b84cf94fb0ec70b4650ba3d78fda9a1f377988bcb1591fe8b',
}

FEATURES = [
    ('/app/backend/app/engine/airplay/server.py', 'PKCS1_OAEP.new(key)', True),
    ('/app/backend/app/engine/airplay/server.py', 'PKCS1_v1_5', False),
    ('/app/backend/app/engine/speaker.py', '").upper() == "OH2P"', True),
    ('/app/backend/app/engine/airplay/speaker_airplay.py', '_flush_volume_updates', True),
]


def sh(*args):
    r = subprocess.run(args, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('container', nargs='?', default='miair-next')
    ap.add_argument('--port', type=int, default=None)
    args = ap.parse_args()

    failed = []

    rc, out, err = sh('docker', 'inspect', '--format', '{{.State.Status}}',
                      args.container)
    if rc != 0:
        print('× 容器不存在或 Docker 不可用:', err.strip())
        return 1
    status = out.strip()
    print(('√' if status == 'running' else '!'), '容器状态:', status)
    if status != 'running':
        failed.append('容器未运行')

    for path, expected in EXPECTED.items():
        rc, out, err = sh('docker', 'exec', args.container, 'sha256sum', path)
        if rc != 0:
            failed.append('%s 读取失败: %s' % (path, err.strip()))
            print('×', path, '读取失败')
            continue
        actual = out.split()[0]
        ok = actual == expected
        print(('√' if ok else '×'), path.replace('/app/backend/', ''), actual[:16])
        if not ok:
            failed.append('%s 哈希不符（补丁未生效或基础镜像版本不对）' % path)

    for path, needle, expect_present in FEATURES:
        rc, out, err = sh('docker', 'exec', args.container, 'grep', '-c', '-F',
                          needle, path)
        count = int((out.strip() or '0')) if rc == 0 else 0
        present = count > 0
        ok = present == expect_present
        label = path.rsplit('/', 1)[-1]
        print(('√' if ok else '×'), '%s %r %s' % (
            label, needle, '存在' if expect_present else '已移除'))
        if not ok:
            failed.append('%s 特征 %r 不符' % (path, needle))

    if args.port:
        url = 'http://127.0.0.1:%d/api/v1/health' % args.port
        try:
            with urllib.request.urlopen(url, timeout=8) as r:
                body = json.loads(r.read().decode())
            ok = body.get('status') == 'ok'
            print(('√' if ok else '×'), 'HTTP 健康:', body)
            if not ok:
                failed.append('health 非 ok')
        except Exception as exc:                     # noqa: BLE001
            print('× HTTP 健康检查失败:', exc)
            failed.append('HTTP 健康检查失败')

    print()
    if failed:
        print('未通过 %d 项：' % len(failed))
        for f in failed:
            print('  -', f)
        return 1
    print('全部通过。注意：这只证明补丁在跑，不证明有声音——仍需自己听。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
