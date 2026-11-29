# 维护、备份与回滚

本页命令仅对读者自己的部署操作，停止/重建会中断播放。先确认当前目录是本项目，勿把已有生产 `data` 指向测试实例。两实例不得同时挂载同一业务数据库或同时注册相同接收器。

## 查看状态

```bash
docker compose ps
docker compose logs --tail=80
```

日志可能带设备名、网络地址、播放URL及登录错误信息，分享前手动检查脱敏，不要公开完整日志。

## 备份

在空闲时段执行。归档留在仓库目录之外，妥善加密保存：

```bash
docker compose stop
umask 077
tar -czf "../miair-private-backup-$(date +%Y%m%d-%H%M%S).tar.gz" data .env
docker compose start
```

如果 tar 失败，也要查明原因并手动恢复服务。备份包含凭据，不能作为GitHub附件上传。勿仅备份密文配置而遗漏同目录加密密钥。备份后检查归档可读性，不在公开终端打印配置内容。

## 重建

普通 `docker compose restart` 不重新构建镜像。补丁已固化到本地构建镜像中，空闲时可验证重建：

```bash
docker compose up -d --force-recreate
```

数据仍通过 `./data` 持久化。不要执行 `docker system prune`、删除数据目录或从不明来源导入数据库作为常规排障。

## 更新与回滚

本项目没有自动升级服务。不要将镜像替换成上游 `latest` 后认为仍有这四处补丁。

更新前：
1. 备份私有数据，记录当前仓库commit与 `docker image inspect miair-next-local:0.6.1-compat1 --format '{{.Id}}'`。
2. 给旧镜像设置自己唯一的备份tag，保留旧仓库checkout。
3. 在新目录、独立数据目录验证新版本，生产与测试不要同时启用相同接收器。按需用另一台主机隔离测试。
4. 验证完成后再选择维护窗口切换。

回滚时将 Compose 的 image 改为事先保留的旧镜像tag，使用 `docker compose up -d --no-build`。数据库若被新版迁移，旧版未必能读，需先停止新版，再把**升级前私有备份恢复到新的空目录**并指向该目录；不要覆盖或删除唯一一份现有数据。

`prepare.sh` 不覆盖已有 `.build/upstream`，防止静默擦除本地修改。准备失败或需要重做时，优先从本仓库重新克隆到新目录，而不是盲目递归删除目录。
