# WinterTown CombatFX

Minecraft 1.20.1 / Forge 47.4.32，Java 17 同一 JAR 用于客户端及专服。基础版可用破盾提示和震动。居民版还可用 Hardcore Revival 救援 HUD 与暮色吸血权杖兼容。两端安装同版可获得全部功能。联网只给声明协议 v1 的客户端发包。

用 `py -3 -B tools/combatfx.py build --jdk <JDK17> --libraries <Forge服务端libraries> --client <Forge客户端SRG_JAR> --mods <居民版已锁定依赖目录> --out <新的证据目录>` 构建。构建执行 Java 回归，生成用固定顺序、时间与权限归档的 JAR 以及命令与 SHA-512 收据。当前锁表对应已验收的本地产物。运行时不打包上游类。

基础版使用 `tools/v06.py client|server --name <隔离目录名> --combat-fx <JAR>` 将工件纳入客户端或服务器的 SHA-512 与清单核对。居民版先按现有工具生成正常暂存包，再运行 `py -3 -B tools/combatfx.py install --jar <JAR> --stage <居民版暂存目录>`。安装拒绝写入 Minecraft 实例目录。关闭功能可移除 CombatFX，没有新增存档字段。独立的 CombatFX 包可与已有数据包的音画叠加。

客户端配置 `wintertown_combatfx-client.toml` 保存震动、提示与救援栏偏好。用 `/combatfx shake off|half|full` 选择镜头强度。Windows 系统禁用界面动画时抑制震动，其他平台可用 JVM 参数 `-Dwintertown.reduceMotion=true`。用 `/combatfx mute` 或 `/combatfx unmute` 切换破盾提示。服务器尊重冬镇 `wt_quiet` 和 `wt_mute` 标签。

`server/BossTransitions` 只观察六个已查证的服务端状态，按当刻变化生成反馈。新的 Boss 事件从该边界接入。未来的多人难度逻辑需要单独服务端规则和验收。
