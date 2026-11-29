# MiAir Next 家庭部署包

将小爱音箱作为 AirPlay / DLNA 接收器使用，可搭配 Music Assistant。本仓库整理一套已在家庭环境使用过的 MiAir Next 部署方式，并将本地音频兼容补丁固化进镜像，避免容器重建后补丁丢失。

**这不是 MiAir 官方仓库，也不是对最新版的替代推荐。** 上游：[deerwan/miair-next](https://github.com/deerwan/miair-next)。本部署包复现历史部署分支，固定源码提交和补丁内容，不追随 `latest`。老版本可能缺少上游后续修复；仅在可信局域网使用，部署前评估上游最新版本。

## 直接交给 AI 部署

将下面这段发给有权限访问你自己Linux主机的AI：

> 请拉取 https://github.com/knight914/miair-next-deploy ，先读 AGENTS.md 和 README.md，检查我的主机、Docker、局域网及已有MiAir部署。新安装使用 scripts/deploy.sh 构建启动；若已有服务，不要擅自停止、覆盖或降级，先按无声专项教程核对。完成后给我管理页面地址，由我自己登录小米账号并验证声音。不要索取或上传我的凭据，不要开放公网。

仓库已经整合部署脚本、四文件兼容补丁和MA无声排查；无需AI另找作者私有文件。**仍需自己的Linux主机、构建网络和账号初始化；不是保证所有机型一键有声的预构建镜像。**

## MA投放小爱没有声音？先看这里

**[专项教程：Music Assistant → MiAir → 小爱，进度走但无声的排查与修复](docs/music-assistant-no-sound.md)**

覆盖MA与手机投放差异、RAOP RSA-OAEP、ALAC解码、OH2P的MP3输出、音箱HTTP回连、音量为零及断流排查，并说明现有补丁究竟解决哪一层、哪些试验修复尚未验收。已有MiAir的读者不必先重装。

此前独立的[小爱语音点歌接入MA教程](https://github.com/knight914/fnmusic-miot-music-assistant/blob/main/docs/DEPLOYMENT.md)也已收录链接；语音触发与音频投放是两条链路，不混为一谈。

## 需要什么

- Linux 主机 / NAS，Docker Engine 与 Docker Compose v2；x86-64 或 ARM64。
- 主机、手机和音箱处在可互通的局域网；允许 mDNS / SSDP 组播及音箱回连主机。
- 自己的小米账号和受支持的小爱音箱；首次登录在自己的管理页面完成。
- Git、Python 3、patch；构建时可访问 GitHub、Docker Hub、Debian、PyPI 与 npm 源。**不需要 Home Assistant，不需要开放公网端口。**

历史环境使用过 Xiaomi 智能音箱 Pro（OH2P）与 Redmi 小爱触屏音箱 Pro 8（X08E）。这不代表所有固件、网络、机型均兼容，也不保证多房间精确同步。

## 快速部署

```bash
git clone https://github.com/knight914/miair-next-deploy.git
cd miair-next-deploy
cp .env.example .env
# 先阅读 .env，按需修改 Web 端口；多网卡主机设置自己的局域网 IP。
./scripts/deploy.sh  # 新安装：环境检查 → 固定源码与补丁校验 → 构建 → 启动
# 检测到已有MiAir或data时会退出，避免覆盖现有部署。
```

访问 `http://<你自己的主机局域网IP>:8300`，创建独立管理员账号，按面板提示登录自己的小米账号，选择自己的音箱并启用 AirPlay / DLNA。首次启用后，用手机选择相应的 MiAir 接收器测试。

> 仓库不含账号、Cookie、token、设备ID、真实家庭地址或生产配置。运行数据由你的实例首次启动生成。不要向任何人索要或复制他人的 `data/`。

### 网络注意事项

使用 `network_mode: host`，不配置 `ports:`。Web 端口冲突时只改 `.env` 的 `MIAIR_WEB_PORT`。AirPlay / DLNA 还需要动态音频端口，**只放通 8300 不足以完成播放**。检查 NAS 防火墙、AP 客户端隔离、VLAN 和 mDNS 转发。容器不能绑定到 Tailscale 地址后期待普通音箱自动访问。

多网卡主机可将 `MIAIR_HOSTNAME` 设置为音箱能访问的主机局域网地址。该值不是域名，也不是手机IP。不要使用 `127.0.0.1`、容器桥接IP或公网地址。Windows / macOS Docker Desktop 的组播和 host 行为不在本教程验证范围内。

## 验收：健康不等于有声音

```bash
curl --fail http://127.0.0.1:8300/api/v1/health
docker compose ps
docker compose logs --tail=80
```

按顺序检查：

1. 管理页可以创建管理员并登录，小米账号显示正常。
2. 手机能发现目标接收器，每次只测试一台音箱。
3. 用已知可播放音源实际播放，**亲耳确认出声**，再测试暂停 / 续播 / 音量。
4. 接入 Music Assistant 后，分别验证单机，再建立全屋组。
5. 非播放时段重建容器，确认配置仍保留、声音正常。重建会中断当前播放，请自行选择时间。

ALAC 解码成功、非零 PCM、播放进度增长、云端 API 返回成功，都不是听感验收的替代品。

## 可选：Music Assistant / Home Assistant

在 Music Assistant 中启用 AirPlay 提供者，发现 MiAir 接收器后分别命名。两台设备若共用桥接主机IP，不要单凭IP判断它们是同一音箱；核对设备名、协议标识与实际声音。如果同时启用 DLNA 导致重复或错误自动合并，可暂时关闭 MA 的 DLNA 提供者，用 AirPlay 单协议排查；这不是所有环境都必须关闭的设置。

先验证独立播放，再创建静态组，按自己发现的播放器选择成员。不要照抄其他人的 player_id / entity_id，也不要把手机网页播放器当成必须的全屋主队列。MA 组不等于硬件时钟同步，本项目不保证严格无延迟同步。

Home Assistant OS 不是普通 Linux Docker 宿主机。本教程的 Compose 命令用于具有 Docker 管理权限的 Linux / NAS；不建议为此关闭 HAOS 保护模式、挂载 Docker socket 或改动 Supervisor。使用 HAOS 时可部署到同局域网另一台 Linux 主机，再由 HA / MA 发现。

## 配置与持久化

运行数据持久化到 `./data:/app/data`。账号信息只在自己的面板输入，不写进 Compose 或 Git。补丁作为构建产物写入镜像，不依赖手工 `docker cp` 或 `docker commit`。

- [补丁、版本来源与限制](docs/patches.md)
- [备份、更新与回滚](docs/maintenance.md)
- [安全与脱敏清单](SECURITY.md)

不要使用面板更新、Watchtower 或 `latest` 自动替换这套补丁镜像。升级上游前先在独立环境检查补丁是否已合入或接口是否改变。

## 许可证与致谢

MiAir Next 上游及本仓库衍生补丁遵循 **GPL-3.0-or-later**，保留 LICENSE 与 NOTICE。基础镜像来自上游，源码与可重建方法见补丁说明。感谢 MiAir Next、xiaomusic、Shairport Sync 与相关开源社区。不要把本仓库当作小米官方服务或付费兼容承诺。
