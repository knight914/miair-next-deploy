"""构建期第二关：确认补丁文件已落地且可被 Python 解析。"""
import ast
import hashlib
import pathlib
import sys

EXPECTED = {
    '/app/backend/app/engine/airplay/server.py':
        'c25d449b9de634984285650ef819e34c39dd86ab323c84b1833f48c3f3a638a6',
    '/app/backend/app/engine/speaker.py':
        '84db1a29bd8ed3ec8781f2f49c5c111a76b19fbd0252bcae2a73b95ba04f8592',
    '/app/backend/app/engine/airplay/speaker_airplay.py':
        '2c016c641a5db63b84cf94fb0ec70b4650ba3d78fda9a1f377988bcb1591fe8b',
}

failed = []
for path, expected in EXPECTED.items():
    p = pathlib.Path(path)
    data = p.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        failed.append('%s\n  期望 %s\n  实际 %s' % (path, expected, actual))
        continue
    try:
        ast.parse(data)
    except SyntaxError as exc:
        failed.append('%s 语法错误: %s' % (path, exc))
        continue
    print('after OK   %s' % path)

# 补丁特征必须真实存在，防止“文件对了但补丁丢了”这种静默失败
checks = [
    ('/app/backend/app/engine/airplay/server.py', 'PKCS1_OAEP.new(key)'),
    ('/app/backend/app/engine/airplay/server.py', 'PKCS1_v1_5'),
    ('/app/backend/app/engine/speaker.py', '").upper() == "OH2P"'),
    ('/app/backend/app/engine/airplay/speaker_airplay.py', '_flush_volume_updates'),
]
for path, needle in checks:
    text = pathlib.Path(path).read_text(encoding='utf-8')
    present = needle in text
    expect = needle != 'PKCS1_v1_5'   # 只有旧算法必须消失
    if present != expect:
        failed.append('%s: 特征 %r 期望%s，实际%s' % (
            path, needle, '存在' if expect else '消失', '存在' if present else '消失'))
    else:
        print('feature OK %s -> %r' % (pathlib.Path(path).name, needle))

if failed:
    print('\n补丁落地校验失败：')
    print('\n'.join(failed))
    sys.exit(1)

print('\n三处兼容补丁全部就位。')
