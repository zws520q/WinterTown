# 冬日小镇 0.7.5 客户端

1. 在 PCL2 选择 Minecraft 1.20.1、Forge 47.4.32，创建名为 `WinterTown-0.7.5` 的独立版本。开启版本隔离后退出 PCL2。已有同名实例时请选另一个新版本名。
2. 解压朋友包，在解压目录运行 `install-fancymenu.bat` 和 `install-shaders.bat`。两个脚本都通过 Modrinth 的锁定版本下载并验证 SHA‑512。将解压出的 `WinterTown-0.7.5` 内的配置、模组、资源包、光影和蓝图复制到新版本目录，保留该目录的 Forge 启动文件。
3. Java 选 17，版本内存设为 7 GiB。如需为该版本额外指定 JVM 参数，可使用 `-XX:+UseG1GC -XX:MaxGCPauseMillis=100`。
4. 启动后在「多人游戏」添加服主提供的地址。翻滚 R，钩索 C，回收单钩 Shift+C，任务书 K，职业树 O，投影 M。建筑小帮手的设置和范围分别是小键盘 `*` 和 `-`。

## 光影

默认启用 [Complementary Shaders – Unbound r5.10.1，由 EminGT 创作](https://modrinth.com/shader/complementary-unbound/version/6R8q1g3h)。按 **F7** 开关，按 **F9** 打开光影菜单，可切换 [Photon Shaders v1.4](https://modrinth.com/shader/photon-shader/version/BnGklH5y)。两套预设均启用各自的原生手持照明。

**进入 Blue Skies 的 Everbright 或 Everdawn 前，按 F7 关闭光影。** 回到主世界可再次按 F7 开启。

客户端共 144 个模组。FancyMenu 与 Oculus 由官方来源补齐，两套光影 ZIP 也由玩家从官方源获取。朋友包提供配置、预设和 `SHADER_ASSETS.lock.json`。许可见 [FancyMenu](https://github.com/Keksuccino/FancyMenu/blob/master/LICENSE.md)、[Oculus](https://modrinth.com/mod/oculus)、[Complementary](https://github.com/ComplementaryDevelopment/ComplementaryReimagined/blob/main/License.txt) 与 [Photon](https://github.com/sixthsurge/photon/blob/main/LICENSE)。
