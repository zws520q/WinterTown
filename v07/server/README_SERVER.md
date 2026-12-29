# 冬日小镇 0.7.0 开服

本包使用 Minecraft 1.20.1、Forge 47.4.32 与 Java 17。将 ZIP 解压到一个全新的服务端目录。Windows 运行 `start-server.bat`，Linux 或 macOS 运行 `sh start-server.sh`。初次启动会从 Forge 官方仓库下载并核验安装器，然后安装服务端。首次生成 `eula.txt` 后，阅读其中链接的 EULA。接受后将该文件的 `eula` 设为 `true`，再运行同一个脚本。

默认使用 G1GC，初始 2 GiB、上限 6 GiB。小型服可把 `WT_XMX` 设为 `4G`，多人或区块预生成时可在系统内存允许的情况下设为 `8G`。若 PATH 中的 Java 版本不同，用环境变量 `WT_JAVA` 指定 Java 17 可执行文件。建议生成 `server.properties` 后设置 `view-distance=8` 与 `simulation-distance=5`，按实测 MSPT 调整。

启用正版验证，按需开启白名单。朋友使用同版客户端在「多人游戏」添加你提供的服务器地址。服务器启动完成后输入 `stop` 正常保存并退出。

## 区块预生成

首轮建议在无玩家时运行 `chunky world minecraft:overworld`、`chunky center 0 0`、`chunky radius 1000`、`chunky start`。用 `chunky progress` 查看进度，必要时用 `chunky pause` 暂停。先观察生成范围的磁盘占用与 tick 时间，再考虑扩大半径或为独立维度另建任务。维护期间逐个维度运行。

世界首启会从 `defaultconfigs` 读取首领扩血与闪避默认值。多人参战扩血适用于锁定版本的米诺菇、遗忆守卫。已存在的服务端世界会使用该世界自己的 `serverconfig`。
