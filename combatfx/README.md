# WinterTown CombatFX

Minecraft 1.20.1 / Forge 47.4.32，Java 17 同一 JAR 用于客户端及专服。基础版可用破盾提示和震动。居民版还可用 Hardcore Revival 救援 HUD 与暮色吸血权杖兼容。两端安装同版可获得全部功能。联网只给声明协议 v1 的客户端发包。

用 `py -3 -B tools/combatfx.py build --jdk <JDK17> --libraries <Forge服务端libraries> --client <Forge客户端SRG_JAR> --mods <居民版已锁定依赖目录> --out <新的证据目录>` 构建。构建执行 Java 回归，生成用固定顺序、时间与权限归档的 JAR 以及命令与 SHA-512 收据。当前锁表记录本地工件的校验值。运行时不打包上游类。

基础版使用 `tools/v06.py client|server --name <隔离目录名> --combat-fx <JAR>` 将工件纳入客户端或服务器的 SHA-512 与清单核对。居民版先按现有工具生成正常暂存包，再运行 `py -3 -B tools/combatfx.py install --jar <JAR> --stage <居民版暂存目录>`。安装拒绝写入 Minecraft 实例目录。关闭功能可移除 CombatFX，没有新增存档字段。独立的 CombatFX 包可与已有数据包的音画叠加。

客户端配置 `wintertown_combatfx-client.toml` 保存震动、提示与救援栏偏好。用 `/combatfx shake off|half|full` 选择镜头强度。Windows 系统禁用界面动画时抑制震动，其他平台可用 JVM 参数 `-Dwintertown.reduceMotion=true`。用 `/combatfx mute` 或 `/combatfx unmute` 切换破盾提示。服务器尊重冬镇 `wt_quiet` 和 `wt_mute` 标签。

`server/BossTransitions` 继续观察天鲸王、灾厄教父、末影守卫和九头蛇。焰魔和暮色巫妖由 Java 的原生战斗写点提供盾事件。

## 0.5.0 焰魔与暮色巫妖

焰魔使用 Cataclysm 3.31 和 Lionfish API 3.0，暮色巫妖使用 Twilight Forest 4.3.2508。两端用 0.5.0 并部署配套 Paxi 数据包。客户端的对应声音来自已启用的 `WinterTown-Boss-FX` 资源包。Java 会在旧破盾函数仍有效时停止对应的新发送。

隔离服可用 JVM 参数 `-Dwintertown.combatfx.bossAudit=true` 记录 `BossShieldAudit`。按 `seq` 关联 `truth`、`decision` 和 `send`。`frame=-1` 表示巫妖的盾层写入没有对应动画帧。默认关闭日志。

## 0.3.0 正式联动

WinterTown 0.7.0 在双端使用同一个 0.3.0 工件。服务器世界的 `wintertown_combatfx-server.toml` 开启 `dodgeEnabled` 后，独立的 `dodge` 通道协商起滚、格数与剩余动作。服务端接管 Combat Roll 1.3.3 的起滚许可和一次权威水平速度同步。关闭联动时，配套恢复原生 Combat Roll 配置并重启双端。

新增了以实扣血、真实挡伤和闪避拦截为依据的短反馈。兼容的连接单独接收 `cue` 通道，原有破盾与救援继续使用 `feedback` v1。常规版启用米诺菇和遗忆守卫扩血，锁定原有参战计数和血量比例算法。灾变和永恒星光实体不进可写名单。正式包没有打开额外的阶段限伤。

构建输入来自锁表中的 Combat Roll、Rehooked、暮色森林、Balm 和 Hardcore Revival。构建工具会执行旧回归及新增的充能、时序、连击音高与低血警兆断言。镜头、旁观视听与多人时延需要随实际客户端复核。

## 0.2.0 多人首领试点

服务端配置位于世界的 `serverconfig/wintertown_combatfx-server.toml`。`observe` 控制观察，`scaleVerifiedTargets` 是扩血的总开关，`notices` 控制一次性淡雾提示。保护默认 `OFF`。经验证的必演首领才可选 `TRANSITION`（1–20 刻），无必演阶段才可选 `ROLLING`（20 刻窗口，默认 12% 预算、超额保留 35%）。观察及版本受限的首领维持原生战斗。冷热更改时，保护期参数在下场采样，紧急关闭扩血会撤回自有修饰。

0.2.0 的生产写入白名单为空。该版先观察米诺菇和遗忆守卫的已接受伤害、真实格挡及明确归属的完成救援。所有未知贡献、无主伤害及机制来源保持原生处理。运行 `tools/combatfx.py build` 会执行生命比例、独立资格、软限和阶段窗口的测试。隔离验证可显式使用 JVM 参数 `-Dwintertown.combatfx.labFixtures=true` 和标记 `combatfx_fixture` 的原版巨人。附加 `combatfx_phase_fixture` 选择 50% 测试血线。使用 `combatfx_phase_active` 和 `combatfx_phase_complete` 模拟已知阶段。正式服及其他首领无需设置这些标记。

扩血只改自有的最大生命乘总值修饰。关闭扩血后核查隔离测试实体脱战、卸载及属性恢复，再卸载模组。无可靠会话证据的载入实例停止新增写入，安全脱战或关闭扩血时清理。联机强度、原生阶段和镜头表现需要真人复核。

## 0.4.0 剧情字幕与收招

剧情通道有 26 个首次事件，涵盖 21 个首领初遇和 5 个其他事件。客户端配置 cinematicSubtitles 控制字幕，sounds 与 soundGain 控制剧情风铃。滚动第 4、5 刻可预按反击或发钩，有效输入在动作结束后交回原生逻辑。服务端确认完美闪避后，本人收到短破风、屏侧微闪和脚侧粒子。perfectDodgeFovPulse 默认关闭，reduceMotion 关闭侧闪并减少粒子。暴击沿用原版音效。

字幕按 UI 定案使用 350／2600／550 毫秒，原始剧情清单中的展示时长仅为文案预览提示。
