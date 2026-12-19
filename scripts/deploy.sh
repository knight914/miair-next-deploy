#!/bin/sh
# 新部署专用。检测到任何已有 MiAir（含已停止的）立刻退出，绝不覆盖。
# 兼容三种宿主机：docker compose 插件 / docker-compose / 只有 docker（无 buildx）
set -eu
cd "$(dirname "$0")/.."

if [ "$(uname -s)" != Linux ]; then
  echo '需要 Linux Docker 主机（HAOS / Docker Desktop 不在本脚本适用范围内）。' >&2
  exit 1
fi

for cmd in docker python3; do
  command -v "$cmd" >/dev/null || { echo "缺少依赖: $cmd" >&2; exit 1; }
done
docker info >/dev/null

# --- 自检仓库完整性：缺文件时给出明确提示，而不是让 docker build 报天书 ---
missing=''
for f in Dockerfile compose.yaml verify_before.py verify_after.py \
         files/server.py files/speaker.py files/speaker_airplay.py scripts/check.py; do
  [ -f "$f" ] || missing="$missing $f"
done
if [ -n "$missing" ]; then
  echo "仓库不完整，缺少:$missing" >&2
  echo '多半是下载不完整（例如 Git LFS/代理截断）。重新执行：' >&2
  echo '  git clone https://github.com/knight914/miair-next-deploy.git' >&2
  exit 1
fi

# --- 平台与架构预检 ---
arch=$(uname -m)
case "$arch" in
  x86_64|amd64|aarch64|arm64) ;;
  *) echo "未验证的架构 $arch：官方镜像只发布 amd64 / arm64。" >&2 ;;
esac

# --- 选 compose 后端 ---
if docker compose version >/dev/null 2>&1; then
  COMPOSE='docker compose'
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE='docker-compose'
else
  COMPOSE=''
  echo '未检测到 compose，将使用原生 docker build / docker run（等价结果）。'
fi

# --- 安全闸门 ---
if [ -e data ]; then
  echo '已存在 data/ 目录：拒绝自动部署。已有实例请读 docs/maintenance.md。' >&2
  exit 1
fi
existing=$(docker ps -a --format '{{.Names}} {{.Image}}')
if printf '%s\n' "$existing" | python3 -c 'import sys; sys.exit(0 if "miair" in sys.stdin.read().lower() else 1)'; then
  echo '检测到已存在的 MiAir 容器（含已停止的）：不做任何改动，请手工核对。' >&2
  exit 1
fi

[ -f .env ] || cp .env.example .env

# --- 读 .env ---
eval "$(python3 - <<'PY'
import pathlib, shlex
port, hostname, base = '8300', '', 'mrdeer1997/miair-next:0.11.1'
for line in pathlib.Path('.env').read_text().splitlines():
    line = line.strip()
    if not line or line.startswith('#') or '=' not in line:
        continue
    k, v = line.split('=', 1)
    v = v.strip().strip('"\'')
    if k.strip() == 'MIAIR_WEB_PORT': port = v or '8300'
    elif k.strip() == 'MIAIR_HOSTNAME': hostname = v
    elif k.strip() == 'MIAIR_BASE_IMAGE': base = v or base
print('WEB_PORT=%s' % shlex.quote(port))
print('HOSTNAME_=%s' % shlex.quote(hostname))
print('BASE_IMAGE=%s' % shlex.quote(base))
PY
)"

# --- 端口 / 磁盘预检，只探测不停止任何服务 ---
python3 - "$WEB_PORT" <<'PY'
import socket, sys
port = int(sys.argv[1])
if not 1 <= port <= 65535:
    raise SystemExit('MIAIR_WEB_PORT 非法: %s' % port)
s = socket.socket()
try:
    s.bind(('0.0.0.0', port))
except OSError:
    raise SystemExit('端口 %d 已被占用：先查是什么占的，不要盲目停服务' % port)
finally:
    s.close()
print('端口预检通过:', port)
PY

avail_kb=$(df -Pk . | awk 'NR==2 {print $4}')
if [ "${avail_kb:-0}" -lt 4194304 ]; then
  echo "磁盘可用空间不足 4GB（当前 $((avail_kb/1024))MB）。" >&2
  exit 1
fi

# --- 构建 ---
echo "=== 拉取基础镜像 $BASE_IMAGE 并应用 3 处兼容补丁 ==="
if [ -n "$COMPOSE" ]; then
  $COMPOSE build --pull
  echo '=== 启动 ==='
  $COMPOSE up -d
else
  docker pull "$BASE_IMAGE"
  docker build --build-arg "BASE_IMAGE=$BASE_IMAGE" -t miair-next-local:0.11.1-compat .
  mkdir -p data
  if [ -n "$HOSTNAME_" ]; then
    docker run -d --name miair-next --network host --restart unless-stopped \
      -e "MIAIR_WEB_PORT=$WEB_PORT" -e "MIAIR_HOSTNAME=$HOSTNAME_" \
      -v "$PWD/data:/app/data" miair-next-local:0.11.1-compat
  else
    docker run -d --name miair-next --network host --restart unless-stopped \
      -e "MIAIR_WEB_PORT=$WEB_PORT" \
      -v "$PWD/data:/app/data" miair-next-local:0.11.1-compat
  fi
fi

sleep 10
echo
echo '=== 部署自检 ==='
python3 scripts/check.py miair-next --port "$WEB_PORT" || {
  echo '自检未通过，看日志：docker logs --tail 100 miair-next' >&2
  exit 1
}

cat <<TXT

管理页面：http://<本机局域网IP>:$WEB_PORT
接下来由你自己完成：
  1. 创建管理员账号
  2. 登录你自己的小米账号，选择音箱，启用 AirPlay / DLNA
  3. 手机实际播放并亲耳确认出声

补丁就位 ≠ 有声音。验收清单见 README.md。
TXT
