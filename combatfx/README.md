# WinterTown CombatFX

Minecraft 1.20.1 / Forge 47.4.32，Java 17 同一 JAR 用于客户端及专服。基础版可用破盾提示和震动。居民版还可用 Hardcore Revival 救援 HUD 与暮色吸血权杖兼容。两端安装同版可获得全部功能。联网只给声明协议 v1 的客户端发包。

用 `py -3 -B tools/combatfx.py build --jdk <JDK17> --libraries <Forge服务端libraries> --client <Forge客户端SRG_JAR> --mods <居民版已锁定依赖目录> --out <新的证据目录>` 构建。构建执行 Java 回归，生成用固定顺序、时间与权限归档的 JAR 以及命令与 SHA-512 收据。当前锁表对应已验收的本地产物。运行时不打包上游类。

基础版使用 `tools/v06.py client|server --name <隔离目录名> --combat-fx <JAR>` 将工件纳入客户端或服务器的 SHA-512 与清单核对。居民版先按现有工具生成正常暂存包，再运行 `py -3 -B tools/combatfx.py install --jar <JAR> --stage <居民版暂存目录>`。安装拒绝写入 Minecraft 实例目录。关闭功能可移除 CombatFX，没有新增存档字段。独立的 CombatFX 包可与已有数据包的音画叠加。

客户端配置 `wintertown_combatfx-client.toml` 保存震动、提示与救援栏偏好。用 `/combatfx shake off|half|full` 选择镜头强度。Windows 系统禁用界面动画时抑制震动，其他平台可用 JVM 参数 `-Dwintertown.reduceMotion=true`。用 `/combatfx mute` 或 `/combatfx unmute` 切换破盾提示。服务器尊重冬镇 `wt_quiet` 和 `wt_mute` 标签。

`server/BossTransitions` 只观察六个已查证的服务端状态，按当刻变化生成反馈。新的 Boss 事件从该边界接入。未来的多人难度逻辑需要单独服务端规则和验收。

## 0.2.0 多人首领试点

服务端配置位于世界的 `serverconfig/wintertown_combatfx-server.toml`。`observe` 控制观察，`scaleVerifiedTargets` 是扩血的总开关，`notices` 控制一次性淡雾提示。保护默认 `OFF`。经验证的必演首领才可选 `TRANSITION`（1–20 刻），无必演阶段才可选 `ROLLING`（20 刻窗口，默认 12% 预算、超额保留 35%）。观察及版本受限的首领维持原生战斗。冷热更改时，保护期参数在下场采样，紧急关闭扩血会撤回自有修饰。

按定稿，生产写入白名单为空。米诺菇及遗忆守卫先观察已接受伤害、真实格挡及明确归属的完成救援。所有未知贡献、无主伤害及机制来源保持原生处理。运行 `tools/combatfx.py build` 会执行生命比例、独立资格、软限和阶段窗口的测试。隔离验证可显式使用 JVM 参数 `-Dwintertown.combatfx.labFixtures=true` 和标记 `combatfx_fixture` 的原版巨人。附加 `combatfx_phase_fixture` 选择 50% 测试血线。使用 `combatfx_phase_active` 和 `combatfx_phase_complete` 模拟已知阶段。正式服及其他首领无需设置这些标记。

扩血只改自有的最大生命乘总值修饰。关闭扩血后核查隔离测试实体脱战、卸载及属性恢复，再卸载模组。无可靠会话证据的载入实例停止新增写入，安全脱战或关闭扩血时清理。联机强度、原生阶段和镜头表现需要真人复核。
