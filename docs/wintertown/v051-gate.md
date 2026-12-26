# 冬日小镇 0.5.1 隔离服验收

2026-12-26 本机验收。代码基线 `4658c8f8745a66770ed1ed664d571ec2e49c4df4`，策划只读参考 `wt-life-plan` 的 `bbce083`。工程分支仅做本地交付。

## 实装与证据

根目录 `C:\Users\hp\WinterTownLab\v051-gate`，下文路径相对此处。只读使用实验室既有 0.4、0.5 下载缓存、已安装的 Forge 库及实验室已有的 EULA 记录。为本次专服单独复制 libraries，未链接老板的启动器或存档。Java 17.0.10，Minecraft 1.20.1，Forge 47.4.32，回环地址 127.0.0.1。世界为新建 WinterTownTrial。

- `client`、`rc-client` 各 109 个 JAR，`final` 101 个。各自的 `sha512.json` 和 `verification.json` 记录完整文件集、提供者和依赖边。新增 6 个包两端逐字节计算 SHA-512，均与 [锁表](../../v051/versions.lock.json) 一致。两份客户端只暂存，未启动。
- 服务端 `final/console.log`、`final/logs/latest.log` 和 `final/process.json` 记录本次启动。Done 80.950 秒，从启动进程到检测 Done 143.63 秒。控制台依次发送 `datapack list enabled`、`stop`，世界保存完成，退出 0，总计 162.88 秒。Paxi 加载 wintertown、wintertown_create 和 wintertown_adventure。FTB 加载 15 章 594 题。
- `final/audit.json` 保留 4 条已知错误。专服侧加载客户端 Screen、things 资源标记缺失各 1 条，Majrusz 两个联网版本检查失败。未发现配方或 Mixin 的 ERROR。与 0.5.0 既有例外匹配。该结果仅覆盖服务端冷启动和保存。
- `final/registry.tsv` 由 [LifeProbe](../../tools/LifeProbe.java) 在 Done 后通过专服线程只读遍历 ForgeRegistries，查询方块完整合法状态、物品默认栈及胡萝卜配置。与本服保存的 level.dat 比对物品 12,245、方块 9,296，两个集合分别一致。[states.json](../../v051/states.json) 保存本次 JAR 摘要、原始快照 SHA-512 和蓝图使用的状态全集。离线校验通过后还会重新对照整份本机快照。
- `evidence/acceptance.json` 为汇总记录，`evidence/commands.txt` 保留执行过程，包括调试轮次。`evidence/release/tests.json` 和同目录各日志是最终回归依据。项目不提交游戏 JAR 或存档。

|新增模组|版本|物品|方块|
|---|---|---:|---:|
|生活调味料胡萝卜版|1.15.1|1|0|
|水产业|2.5.7|123|5|
|水产乐事|1.1.1|32|8|
|星露谷钓鱼|3.9|16|1|
|草药茶饮|1.0.11|40|37|
|Let's Do API|1.2.15|0|2|

保留 Create 6.0.8、Storage Drawers 12.15.1、农夫乐事 1.3.4、节气 0.15.6.2 和 Architectury 9.2.14。草药茶饮声明 Architectury 9.1.12 起，API 声明 9.0.8 起。API 同一 JAR 还提供 Terraform 7.0.1。水产乐事本版清单只声明 Minecraft 1.20.1 为强制项，实际锁表同时强制水产业和农夫乐事存在。节气联动、钓鱼界面、野生植物与客户端渲染待实测。

## 吃新菜与图鉴

初次隔离服 `server` 按营养 4 启动，Done 71.418 秒，退出 0。九款茶和咖啡营养均为 2，全部被过滤。按策划饮品条款，最终服改为 2，黑名单列出 96 个具体 ID，含常见生肉、生鱼、浆果、干海带、面包片和未完成品。白名单留空。Jar 方法 `SOLCarrotConfig.shouldCount` 要求同时满足营养与允许列表，非空白名单会取代黑名单，无法豁免营养门槛。反汇编见 `evidence/carrot.txt`。

基础 10 心，6、12、20、30、42、56、72、90、110、135 种新食物各加 1 心。该机制最多额外 10 心，合计 20 心即 40 HP，其他来源的属性加成另计。只累计生存模式，死亡不重置。实读配置与预置值一致。按物品注册名计心，九款茶饮全部通过判定，酿酒模组的 16 种零营养饮品不计入。实际吃满六道菜、多人死亡与血条界面待测。

`catalog/catalog.json` 和 `catalog/catalog.md` 共用同一份记录。446 项食物和 51 项饮品有食物属性，另列 57 条仅有进食或饮用动作的候选。334 项通过模组计心判断。图鉴记录新增模组全部 265 条物品与方块、30 种鱼获、9 款茶和咖啡、厨具、98 件机械核心物品，以及新增包内的 548 条简中键值。104 条没有直接匹配的中文名，分别来自未提取的原版语言资产、水产乐事缺简中、草药茶饮等键名差异。异键和参考名仅供图鉴阅读。

## 蓝图使用与验证

[受管目录](../../client/schematics/wintertown_starter/) 只放六张蓝图和清单。部署遇同名不同内容会在写入前停止。Create 6.0.8 的 ClientSchematicLoader.refresh 使用 Files.list 且跳过目录，见 `evidence/loader.txt`。**要在蓝图桌选择，请玩家将需要的文件另存到实例 schematics 根目录并避开同名文件。** 脚本不会代为写入根目录。游戏内投影、蓝图大炮打印、方向、过滤、红石和负载运转均待实测。

这些结构只保存静态方块状态。为留出检修和接线空间，部分尺寸超过策划建议。下表为本地验收与启动前需做的操作。

|文件|状态合法|方块|现场接线与调试|
|---|---:|---:|---|
|wt_01_waterwheel_tower.nbt|10/10|87|两轮同轴，侧边布置同向水流。齿轮箱向上接两级大带小，依次检查低速轴与两档输出。|
|wt_02_4in1_workshop.nbt|16/16|88|分别向石磨、冲压机、搅拌器和两路风机输入动力。树叶含水后水洗，另一路营火烟熏。|
|wt_03_cobble_iron_mill.nbt|29/29|138|先断开钻头离合，核对两端轴与皮带连接。两侧树叶含水，钻头前上方再放熔岩。石磨下料到带，水洗段确保经过风区有足够停留时间。侧漏斗筛燧石，锁定抽屉并加虚空升级，末端混合桶兜底。比较器经衰减线控制钻头离合，实测满仓停机后才允许连续运转。压锭工位需另接铁粒。|
|wt_04_wheat_flour_bakery.nbt|32/32|285|灌溉播种，胶合底盘、收割机、桶与移动接口，确认转向。卸货缓冲桶的智能溜槽只放行小麦，侧漏斗只排种子，种子抽屉锁定并加虚空升级。比较器朝南读桶，北侧八格红石线控制轴承离合。磨粉后可用两侧工位水洗、烟熏。|
|wt_05_frogport_depot.nbt|14/14|92|连接链条与蛙港，设地址、动力和物流网络，登记仓储员。两座库存链接站分别贴在保险库和抽屉管理器对应打包机的东侧。先解包进保险库，智能溜槽只放行已分配的锁定抽屉品类。|
|wt_06_starter_steam_boiler.nbt|19/19|387|检查两座独立的两格见方水池和两处双水车落水槽，缺水时手动补源。两台泵相向送水，各 64 RPM，理论合计 64 mB/t，比四级需求多 24 mB/t。先补水再点火，营火用于被动起步，四级需换四个有燃料的燃烧室。|

返修按实装 [Create 6.0.8 源码](https://github.com/Creators-of-Create/Create/tree/1a1a9a2819b4f89f78caec41b55ed8cb222fa24b) 和 `s5/registry.tsv` 核验。图 03 的侧向吸入与末端截停均使用传送带正上方的黄铜带式漏斗。图 06 每路由一对同轴小水车经过三级大带小增速，分别从锅炉东西两侧送水。每路独立管道与水源，理论供水按转速的一半计算。六图共 120 个状态条目，检查脚本与源码行号在 `evidence/review-fixes`。以上为结构与源码静态验证，旧暂存客户端及旧门禁快照保留返修前版本。

## 复现

使用 Windows Python 3.11 以上及 JDK 17，在本工作区运行。先准备好既有实验室缓存及 `v051-gate/jars` 内的六个锁定文件。部署和启动命令仅用于全新目录，现有证据目录请用审核命令。开发时生成蓝图会先写隔离区原型，审核已有包无需重新生成。

```powershell
$w = 'C:\Users\hp\orca\workspaces\WinterTown\wt-051-eng'
py -3 -B "$w/tools/v051.py" check
py -3 -B "$w/tools/v051.py" client
py -3 -B "$w/tools/v051.py" server --name final
py -3 -B "$w/tools/v051_gate.py" final
py -3 -B "$w/tools/v051_schematics.py" check
py -3 -B "$w/tools/v051.py" client --name rc-client
py -3 -B "$w/tools/v051_catalog.py"
py -3 -B "$w/tools/v051_accept.py"
py -3 -B "$w/tools/v051_gate.py" --regress release
```

最终回归要求 test_pack、test_v04、test_v05、test_v051、pack check、v05 check、v051 check、蓝图对照和 quest-art/verify 全部退出 0。追加回归换一个未使用过的报告名。第三阶段任务书共 16 章 614 题，47 个发奖节点共 57 条个人手领奖励，其中 L02 [白名单](../../v051/reward_whitelist.json) 占 8 个节点、18 条奖励。历史 149、907、1290 个 ID 与归属均冻结。
