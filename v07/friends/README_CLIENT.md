# 冬日小镇 0.7.0 客户端

1. 在 PCL2 选择 Minecraft 1.20.1、Forge 47.4.32，创建名为 `WinterTown-0.7.0` 的新独立版本。版本隔离开启后退出 PCL2。已有同名实例时请选另一个新版本名。
2. 解压本包。运行 `install-fancymenu.bat`，脚本会从 Modrinth 下载所锁定的 FancyMenu 3.11.2 并验证 SHA‑512。完成后，将解压出的 `WinterTown-0.7.0` 内的配置、模组、资源包与蓝图复制到新版本目录里。保持新版本目录内的 Forge 启动文件。
3. PCL2 的版本内存设为 7 GiB，Java 选 17。如需为该版本额外指定 JVM 参数，可使用 `-XX:+UseG1GC -XX:MaxGCPauseMillis=100`。
4. 启动后在「多人游戏」添加服主提供的地址。两端使用同版本 CombatFX。翻滚 R，钩索 C，回收单钩 Shift+C，任务书 K，职业树 O，投影 M。

压缩包中的客户端模组和外部官方依赖合计 143 件。FancyMenu 的发行许可要求客户端从官方来源获取 JAR，初次配置时需要网络。[FancyMenu 许可](https://github.com/Keksuccino/FancyMenu/blob/master/LICENSE.md)
