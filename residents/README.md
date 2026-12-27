# 来客、常住居民与好友互动 · WinterTown 0.6.0

七位特殊居民入住后都能接单。任务书里，陆准、温禾、石砚在「小镇来信」，许棠、顾衡、苏穗在「小镇来信 · 新邻居」，薇薇安在「小镇来信 · 明天的邮戳」。每位居民给队伍一份主线，给每位玩家各留一份随机日常。游戏里天亮就换新，睡过夜也算。好感按自己寄到的数量增加。详见[接单、送礼与回信](CONTACTQUESTS.md)。

这份试装包含玩家之间的邮寄和倒地救援。原 0.6.0 构建和世界生成保持原样。[实测记录](TESTS.md) · [原三人](roster.json) · [新邻居委托与朋友对话](special_orders.json) · [居民锁表](versions.lock.json) · [好友互动锁表](friends.lock.json) · [订单锁表](orders.lock.json)

## 先在游戏里开镇

拿纸潜行右键钟，在「接待轮换旅客」和「只接待约访」之间选一种。想让谁留下，就先拿纸潜行右键一张空床，再拿纸潜行右键本人，当面确认。全镇共享入住结果。用 `/wttown` 查看来客和住处，普通玩家也能操作。

**请薇薇安来访**时，主手拿紫水晶碎片潜行右键登记好的接待钟，再换纸约访。她入住后，选「伞柄里那封信呢？」开始读个人故事。可以当面给她送礼，每人每天各一次。她会记住你自己的三个选择，最后交给你一本署名的回信。

[来客与入住指南](VISITORS.md)列出了 7 位特殊角色和 36 位普通旅客的来访规则。新档不用放投影、生成世界文件或跑管理员命令。入住时在所选床边寻找相邻的落脚点，有空间时生成最多三站的本地短路线。临时旅客在钟旁等候，不跑寻路。来客簿在主世界存档的 `data/wintertown_visitors.dat`，档案和对话仍由 WH 保存。

## 和朋友一起玩

- **往来**。收件人先认领个人邮箱，寄件人在邮筒里填写对方的游戏名。玩家离线也能收包裹。信封用工作台最上排和最下排各 3 张纸，中间整行留空，一次得到 2 个。相邻两排仍做散页，相邻两列仍做纸堆。原有的礼物盒用 8 张纸围一圈。
- **倒地救援**。靠近倒地队友，按住右键持续 7 秒。服务端按 140 个游戏刻计时，低于 20 TPS 时实际耗时会延长。倒地等待救援仍为默认 2,400 刻，正常速度下约 120 秒。
- **团队主线**。跟居民说话，选第一项查看委托单，整支 FTB 队伍就能寄给这位居民。邮筒里选本名，如「陆准」。主线退件寄到队伍邮箱。
- **个人日常**。选第二项「今天有什么我能帮忙的？（个人日常）」。以后用 `/wtorders` 查自己的进度、好感和关系，邮筒里输入姓氏，选带「·日常」的名字，如「陆准·日常」。错寄或多寄的物品留在原包裹里。

## 在副本里准备双端

1. 用 Minecraft 1.20.1、Forge 47.4.32 准备独立的 [0.6.0](../v06/versions.lock.json) 实例。专服按[联调说明](../docs/SETUP.md)准备。停服或退出单机，保留试装前的完整实例和世界备份。
2. 安装 Python 3.11 以上、JDK 17，确保 `javac` 可用。准备一份已安装 Forge 47.4.32 的专服 `libraries` 目录，以及已安装同版 Forge 客户端的 SRG JAR。两端用同一套输入编译含来客簿界面的扩展。编译不会把游戏类或依赖打进扩展。
3. 按[模组表](../MODS.md)收集七个上游 Forge 文件。`--jar` 指向 WH 文件，另六个放在 `--cache` 指向的缓存目录，默认与 WH 同目录。第三方文件、编译产物、运行目录与存档都留在仓库外。
4. 从仓库根目录运行以下示例。把示例路径换成自己的路径，用原始 0.6.0 的 `mods` 作为输入，输出指向新目录。单机只跑客户端那一行。

```powershell
$jar = '..\lab\jars\wh_npcs-forge-1.20.1-1.0.3.jar'
$libs = '..\lab\server\libraries'
$client = '..\lab\client\libraries\net\minecraft\client\1.20.1-20230612.114412\client-1.20.1-20230612.114412-srg.jar'
python -B tools/resident_pack.py client ..\lab\client\mods --jar $jar --libraries $libs --client-srg $client --out ..\lab\trial-client
python -B tools/resident_pack.py server ..\lab\server\mods --jar $jar --libraries $libs --client-srg $client --out ..\lab\trial-server
```

**输出的 `mods` 是完整目录。** 客户端 126 个 JAR，专服 116 个。测试副本使用新目录，旧目录留在副本外备份，避免两份 FTB Quests、FTB Library 或 OELib 同时加载。`--wh-only` 只输出一份 WH 文件，供旧的性能对照使用。

**输出的 `config` 是增量。** 合入测试副本，保留原来的 18 章和其他配置。新增章节和收件人文件见[订单说明](CONTACTQUESTS.md)。已有同名自定义配置时先核对。已有 `config/hardcorerevival-common.toml` 只需把 `rescueActionTicks` 改为 `140`，保留其他值。`config/paxi/datapacks/wintertown_friends` 通过同名配方 `contact:envelope` 覆盖信封，进入测试世界后可用 `/datapack list enabled` 核实已加载。

### 从六人委托 0.4.0 或来客入住 0.3.0 升级

退出游戏、停服并备份实例和世界。在每个客户端和服务端的测试副本中更新三处。

1. 将旧的 `wintertown-orders` JAR 移到实例外备份，换成 `mods/wintertown-orders-1.20.1-0.5.0.jar`，同一时间只留一个版本。
2. 在 `config/ftbquests/quests/chapters/` 下增加 `wintertown_tomorrow.snbt`。若从 0.3.0 升级，另加 `wintertown_neighbors.snbt`。保留所有已有章节。
3. 合入 `config/contactquests/npc_config.json` 里的「薇薇安」。若从 0.3.0 升级，另合入「许棠」「顾衡」「苏穗」。已有的自定义收件人要保留。七个带「·日常」的个人地址由服务端生成。

已有的许棠、顾衡和苏穗在下次开服时自动接入委托，沿用床位、UUID、路线和旧故事。无需搬家、重新约访或导入任何世界文件。只处理来客簿已登记、原版生成 ID 和旧对话入口都匹配且没有自定义阵营的档案。改过名字、入口或阵营的角色请在副本里单独核对。临时来客仍需确认入住。回退时一起恢复原来的模组、配置和世界备份。

**旧投影版**已装 0.2.0 的副本按 0.3.0 的步骤升级，替换对应的旧 JAR。保留原有放置记录、住处和玩家数据。更早的 0.1.0 还需要按下节生成世界数据，在存档端合入 `wh_npcs/dialogues/` 中原三位的个人日常对话，注意保留自定义内容。

WH 此版本的 `META-INF/mods.toml` 第 80 行注释含非法 UTF-8 字节。额外工具先对照精确大小、SHA-1、SHA-512 和清单摘要，仅在内存中跳过这一行注释。原 JAR 与其他模组的严格校验保留。

## 旧版投影放置与联调工具

仅供沿用固定投影、维护旧版对话或复现早期寻路测试。新开镇直接按上面的来客指南操作即可。两条路径共享放置标记，别在接待钟约访期间运行旧放置函数。下表只适用于投影版。

| 投影 | 居民 | 早班 | 午班 | 晚班 | 随身物 |
|---|---|---|---|---|---|
| A03 酒馆 | 温禾 · 酒馆掌柜 | 06:00 柜台备餐 | 11:30 堂前迎客 | 18:00 炉边留座 | 面包 |
| A05 车站 | 陆准 · 站长 | 06:30 票务桌 | 12:00 北月台 | 18:30 值班室 | 时钟 |
| A06 铁匠铺 | 石砚 · 铁匠 | 07:00 铁砧修件 | 12:30 淬火水槽 | 19:00 炉边取料 | 铁锭 |

按游戏时间错开换班。每人三个点，主世界、本地日程、步行距离 24 格、到达半径 1 格，路被封时等待。没有常驻区块、逐刻函数、自动补召居民、自动生产或访问仓库的脚本。区块卸载时不要求持续行走。

在**持有世界的那一端**做一次。先建档并正常退出，再选择以下方式。

**已有建筑。** 下例的三组坐标分别是 A03、A05、A06 对应的 `/place template` 原点。替换成你们世界中实际投影原点的方块坐标。对齐模板本地 `(0,0,0)`，旋转后的包围盒最小角可能在另一边。可在末尾加 `--rotation 90 180 270`，按同一顺序填绕原点顺时针旋转的角度，默认全为 0。支持 0、90、180、270 度，暂不支持镜像或移动单个房间。

```powershell
python -B tools/resident_world.py --out ..\lab\add-world --innkeeper -32 220 64 --stationmaster 0 220 64 --smith 32 220 64
```

**已有 WH 世界。** 如果存档内有 `wh_npcs/factions.json`，生成时在命令末尾追加 `--factions 存档路径\wh_npcs\factions.json`，保留已有阵营。原本就有这三位居民时沿用原坐标和朝向，更新对应档案、对话和阵营。角色 UUID 不变，无需重新放建筑或召唤。保留玩家数据和其他阵营。

**空白测试档。** 在上面这条生成命令末尾加 `--templates`。这会带上三份仓库已有的建筑并打印对应的三条 `/place template` 命令。脚本不会改动世界。游戏内的放置命令会覆盖方块，限在确认空旷的测试场地使用。示例是高空测试坐标，建议创造模式飞行，先在建筑下方铺平台。

1. 把输出的 `wh_npcs/` 与 `datapacks/` 两个目录合入已关闭的世界根目录，与 `level.dat` 同级。保留其他数据包，遇到同名文件先停下核对。
2. 开服或进入单机，用管理员权限运行 `/datapack list enabled`，确认有 `file/wintertown_residents`。选了 `--templates` 的测试档此时再执行生成的三条建筑命令，每条只执行一次。
3. 靠近已完工的建筑执行 `/function wintertown_residents:place`。建筑相距较远时可以分开走访，重复执行只补未成功的角色。生成前检查地标、三处地面、脚部和头顶两格空气及对应区块。收到黄色提示时核对方向，清理站位上的积雪或装饰，并留出能通过的路。检查只覆盖关键方块，无法判断整条路是否通畅。
4. 右键对话。仅在空白测试档中轮流执行 `/time set 2000`、`/time set 8000`、`/time set 14000` 观察到岗，这几条命令会改写主世界日期。要看日常换单，在夜间睡到天亮，或在测试档用 `/time add 24000` 前进一天，再输入 `/wtorders`。站长经过北侧木门，保留原门和门外月台。保持 `config/wh_npcs-common.toml` 中 `allowCarryOnPickup = false`。

每个角色在本世界只有一个固定档案。`/data get storage wintertown_residents:placed` 可查成功标记。不要再用 WH 编辑器导入同一套档案，导入会另建身份。也不要在居民卸载时清标记或强行补召唤。手动移除实体不会清成功标记。需要重放、换地址或处理损坏的测试档时，从加入前的完整备份重新开始。

## 维护来客名册

- [visitors.json](visitors.json) 保存普通班次 `trains`、特殊来信顺序 `specials` 和以角色 ID 为键的 `cast`。普通角色只进一个班次，每班至多 4 人。特殊角色只进来信列表，当前页面有 7 个位置。常住名册最多容纳 45 人。增加角色后同步核对 [名册测试](../tools/test_visitors.py) 中的总人数和车次。
- `name`、`title`、`favorite`、`quote`、`encounter` 和 `settled` 分别用于姓名、身份、喜好、见面、途中故事和入住近况。`hand` 指向整合包已有物品，`color` 为六位大写十六进制衣色，`hat` 控制普通来客的帽子。`skin` 使用[构建工具](../tools/visitor_catalog.py)列出的离线预设，另为薇薇安指定一张细臂 PNG。角色表不接受网络皮肤地址。
- [薇薇安的信](vivian.json)按三次选择生成三页书。指定的本地皮肤随扩展打包，首次约访时写到世界的 `wh_npcs/skins/`，由 WH 同步。已约访或已入住时，重启可补回缺失的文件。同名文件内容不同则保留原文件，请查看服务端日志。游戏不读取启动器皮肤库。当前用于本地试装，公开发布前需核对素材授权。
- 扩展新角色时，保留已经发布的角色 ID。住处、当日名单、WH 对话和档案都引用它。旧三人的名字要与 [roster.json](roster.json) 一致，订单、阵营和常住对话仍由该文件生成。其余特殊角色在 [special_orders.json](special_orders.json) 填订单和朋友对话，姓名和身份沿用名册。改名册后重编两端并更新章节和收件人。除了上面的旧入口升级，已有同名 WH 对话和档案保留，先在副本核对。
- [TownData](bridge/src/town/winter/orders/TownData.java) 保管全镇状态，[TownVisits](bridge/src/town/winter/orders/TownVisits.java) 处理邀请和换班，[TownSites](bridge/src/town/winter/orders/TownSites.java) 检查落脚点。[来客簿界面](bridge/src/town/winter/orders/client/TownScreen.java) 只在客户端加载，确认时由服务端重新检查来客、日期、距离、视线和床位。

## 调试与回退

居民订单会自动记入进度和个人好感。旧版投影数据包带有 `wintertown_residents:orders/bread`、`soup`、`lamps` 三个管理员函数，仅供在副本里模拟对应居民的个人回访标记。它们不交货也不增加好感。`/function wintertown_residents:orders/depart` 会把整个测试世界的剧情切到发车后，正常接单不会调用它。

停服，换回试装前的世界和实例完整备份，客户端同步恢复。不要在已有居民或邮件数据的世界直接移除模组。试验期间的进度保留在试验副本中。

```powershell
python -B tools/resident_pack.py check
python -B tools/test_residents.py -v
python -B tools/test_friend_pack.py -v
python -B tools/test_order_releases.py -v
python -B tools/test_resident_orders.py -v
python -B tools/test_visitors.py -v
```

这些离线检查不需要游戏文件。完整仓库检查用 `python -B tools/v06_checks.py --out ..\lab\checks`，其余依赖与仓库 CI 一致。
