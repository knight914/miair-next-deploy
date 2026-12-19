# MiAir Next 0.11.1 + 家庭兼容补丁
#
# 直接基于上游官方预构建镜像，只在上面替换 3 个 python 文件。
# 不需要从源码编译（省掉 node/pip/ffmpeg 全套构建，从 ~30 分钟降到 ~2 分钟）。
#
# 版本固定：0.11.1（= 上游 commit b53795b）。上游 latest 至今仍未包含
# RSA-OAEP 与 OH2P 两处修复，见 docs/patches.md。
ARG BASE_IMAGE=mrdeer1997/miair-next:0.11.1
FROM ${BASE_IMAGE}

# 上游 0.11.1 的源文件 sha256，构建时强校验。上游若重推同 tag 的不同内容
# （极不推荐，也可能发生），构建会立刻失败而不是产出一个来历不明的镜像。
ARG SHA_SERVER=199692db50bc582686f050591ef8f70f528c33b39ecd12fbdb77ebe6017cea49
ARG SHA_SPEAKER=180ddc848dd59f8da6b8dd3eb53a21e86bdff7334b5af0d709696d7fee352f78
ARG SHA_SPEAKER_AIRPLAY=1302059a632a3365deb64a40ca19102f50ed4e1dcd92b25cfe99d3d6e0c2989f

COPY verify_before.py /tmp/verify_before.py
RUN python3 /tmp/verify_before.py "$SHA_SERVER" "$SHA_SPEAKER" "$SHA_SPEAKER_AIRPLAY"

# 三处兼容补丁后的文件（与作者家用实例运行中的字节完全一致）
COPY files/server.py            /app/backend/app/engine/airplay/server.py
COPY files/speaker.py           /app/backend/app/engine/speaker.py
COPY files/speaker_airplay.py   /app/backend/app/engine/airplay/speaker_airplay.py

# 语法自检 + 落地字节校验，任何一步不符即失败
COPY verify_after.py /tmp/verify_after.py
RUN python3 /tmp/verify_after.py \
    && rm -f /tmp/verify_before.py /tmp/verify_after.py

# 其余保持上游镜像原样：ENTRYPOINT [python run.py]、WORKDIR /app/backend
