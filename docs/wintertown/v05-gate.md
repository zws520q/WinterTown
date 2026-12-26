# 冬日小镇 0.5.0 冒险隔离验收

仅供本机开发。基线 bbce083e2dd7a2c4dcadec1ab8f2656a0f1f3381，包含 main 12d8203 和冒险、生活策划。Windows，Java 17，Forge 47.4.32，四个活动处理器，堆 1 至 6 GiB，回环白名单，零玩家。未触碰启动器实例或旧档。退回时停用新目录，用原版锁和升级前备份，禁止旧版打开新档。

## 复核

证据根为 `C:\Users\hp\WinterTownLab\v05-gate`。从本工作区根目录运行下列命令。输出目录必须是尚未使用的名称，第一次导出的图鉴已保留，重复导出须另选新的实验环境或先保全原件。第三方包只在本机按锁安装，不进开发包或 Git。

```powershell
py -3 -B tools/v05.py check
py -3 -B tools/v05_gate.py regress review-tests
py -3 -B tools/v05_gate.py audit review-audit --client client-v05-rc --server s4
```

## 第三阶段联调

证据根下的 `stage3` 保存计划、六项回归日志、验收脚本及工程增量清单。`head-audit/audit.json` 是先前隔离门禁的基线，复核会比对两端每个模组的 SHA-512。以下命令及实测均限隔离实验室。不要向旧档安装或在已用目录重复暂存。

- `client-v05-rc/verification.json` 记录 103 个锁定模组和 15 章 594 题。配置保留原键位、原版与模组资源、独立血条，默认启用中文、任务插画和首领演出包。`options.txt` 使用无 BOM 的 UTF-8。未开启图形客户端。
- `stage3/s4.py` 使用原隔离 EULA、Forge 库和 95 个锁定模组。`stage3/RegistryProbe.java` 只通过 Java 17 的 premain 接口取得已加载类，收到 Done 后读取当前服的 ServerAdvancementManager。它没有字节码转换器，不增加服务端模组。`runs/s4/runtime-advancements.txt` 是同次运行导出的进度列表，`console.log` 记录 FTB Quests 的 15 章 594 题、八个里程碑、Paxi 三包、81.706 秒 Done 和完整保存。`process.json` 记录 stop 及退出码 0。客户端 Screen、Json Things 标记缺失和两个 Majrusz 版本查询失败另见原日志。
- 暂存时按 C01、C02 实际物品任务生成 397 个隐藏进度。每个玩家首次在物品栏变动中检测到该种物品时加一，进度不撤销，丢弃不扣分。每档取总种类数的百分比并向上取整，饰品为 44、87、131、174，武器为 56、112、168、223。数据包不发物品，八个可引用进度由 FTB 任务关联个人手领取奖。未实测真人拾取、组队和领取，未回填旧记录。
- 独立复核时另选未使用的报告输出目录，运行上面两条 `v05_gate.py` 命令。服务端和客户端可直接只读复核。初期的客户端与专用服证据保留在下节，原阶段的审计逻辑见工程提交 `e5886b6`。

## 第一阶段历史记录

- `plan.txt` 记录开工标准。`raw` 保存 Modrinth 项目、发行记录、下载件和 mods.toml。按 1.20.1 及 Forge 筛选，下载后对照发布方 SHA-512。策划的血条链接失效，改用同作者 [Naku 的项目](https://modrinth.com/mod/enhanced-boss-bars-mod/version/FsQhL7Dx)。Goety 首次超时、第二次 TLS 中断，第三次用 curl 从同一 CDN 成功，见 lock1.log、lock2.log、goety3.log、lock3.log。Goety 在 JAR 的 Forge 和游戏版本范围留下占位符，按发布元数据和实际启动核实。
- `trial.json` 对应 [Twilight Endgame 1.0.0](https://modrinth.com/mod/twilight-endgame)，发行标明暮色，JAR 将 GeckoLib 标为非必需。以 88 个原服文件加候选试启，`runs/trial/console.log` 报缺 software/bernie/geckolib/animatable/GeoItem，无 Done，Java 退出 0 仍判失败。按批准改用保底。候选只留在实验材料中。没有新增服务端演出模组。
- `runs/probe` 生成配置及注册表，`inspect` 保存 JAR 清单和 javap 字节码，`info.py` 读取锻造大厅结构。`runs/final0` 和 `runs/final1` 是中间探测。最终依据为 `runs/final2/process.json`、`console.log`、`logs/debug.log`、`WinterTownTrial/level.dat` 及 `client2`。23:01:35 Done (78.197s)，脚本输入 stop，23:01:39 全维度保存完成，退出 0。日志保留基线客户端 Screen 加载和 Json Things 的 .mcassetsroot 两条 ERROR，另有更新检查连接超时。未见新增致命、配方、函数或战利品表解析错误。
- `acceptance/audit.json` 保存两端散列、嵌套库与依赖提供者、受管配置及数据包核验。服务端新增 7，共 95，248 条必需依赖。客户端新增 11，共 103，279 条必需依赖，另有独立 HUD 资源包。依赖边按 mods.toml 必需标志和端别检查提供者，版本范围留在报告内。客户端未启动，未验证类加载。
- `tests/tests.json` 和同目录五份日志记录真实命令、通过数与退出码。图鉴生成命令为 `py -3 -B tools/v05.py catalog C:\Users\hp\WinterTownLab\v05-gate\runs\final2`。见 `catalog/catalog.json` 和 `catalog/catalog.md`。2,240 个物品、511 个实体、6,127 个中文键，1,762 条表来源记录含原表和覆盖表。30 个登记实体和一位带标签的暮色残响。模型、语言、表内引用分别列出，均不充当注册证据。
- 隔离构建依赖只读的同级 v04-gate 中的 jars、Forge 库与此前获准的隔离 EULA 文件。新文件缓存放 v05-gate 下的 jars。客户端用 `py -3 -B tools/v05.py client C:\Users\hp\WinterTownLab\v05-gate\client3`，服务端同理用 server 和新目录。实验根的 run.py 只在此次授权环境中用于冷启，`py -3 -B C:\Users\hp\WinterTownLab\v05-gate\run.py final3` 会创建另一个新服、运行 commands.txt 中的测试命令并停服。测试命令会召唤实体和放置方块，仅供废弃新档。

## 机制和实测边界

1. Paxi 在专用新服按 wintertown、wintertown_create、wintertown_adventure 顺序自动加载。单人副本使用相同路径 `config/paxi/datapacks`，尚未进单人新世界。兼容层仅在副本解开建筑工具手册配方过滤。实投料、翻书、地形和结构抽检待验。
2. 运行 v05.py 构建时按 tables.json 从锁定 JAR 读取 74 张原表并追加池，覆盖 YUNG 地牢、共用原版矿井表、首领掉落或奖励箱。不要单拷源包，源包不含第三方表。每阶一池固定锻造材料、一池按权重抽取诡厄材料、货币或遗物经验等。末影龙由击杀进度补发三级材料。四档来自铁锭、铸锭模具、钴粒、钴锭，货币为 spur、bevel、sprocket、cog。控制台抽取有掉落，真实箱子、各首领掉落路由和经济平衡待验。
3. Goety 六个 Griefing 键关闭，禁自动袭击、使徒蒸水与转化村民、巨兽毁叶等，普通仆从各类上限至多 8，红石及墓地傀儡各 1，巨兽每人 1、全服 4。按类别限制，未实现跨类别总和上限。灾变 ignore_mobgriefing 设 false 仅取消绕过规则，保留 mobGriefing=true。未证明所有攻击均不会破坏地形，镇内禁战及压力仍需实测。
4. 新档任务副本保留原 ID，13 章 452 题。B00 四条横带、六条路线列及独立末地锚点。已有 A01 至 A04 双向导航。A05 和 A06 文案、背景由后续工单提供后再挂链接。slots.json 给出预留 ID 和坐标。原始 433 题沿用严格旧规则。新增文案可用 alpha.check_book(book, adventure=True) 检查。禁括号英文、嵌套和模板头，保留按键、单位及两个触发命令。奖励默认空，手动个人物品奖只允许白名单 ID 和数量，C01 与 C02 的 F001 至 F004 为四个总里程碑预留。未启用实际奖励，离队重领待双账号验。
5. 暮色按 progress_troll、巨人镐、余烬之灯、最终城堡和屋顶紫色力场定位。站在距力场一至四格的金块祭坛输入 `/trigger wt_crown`，迎战 240 血残响与守卫，半血再召援兵。玩家击杀后为附近队友授予王冠进度并全服贺报，首次祭坛位置放置 Lootr 箱，复战沿用该箱。控制台确认召唤、狂暴标签与箱表，未实测自然登顶、击杀、复战、箱位受阻或双人分配。
6. 默认完整演出，`/trigger wt_fx_toggle` 在完整、仅音效、静音间按玩家切换。字体 wintertown:fx，E001 危、E002 破盾或眩晕、E003 讨伐、E004 死。音效依次使用 wintertown:fx.warn、wintertown:fx.guard_break、wintertown:fx.boss_slain、wintertown:fx.player_death、wintertown:fx.chest_gather。开关只管数据包演出，客户端模组光柱按本地配置显示。未修改美术或音效包。
7. 控制台在人工场景读到 guard、phase、ritual、stun 各 1，娜迦绿点五帧后读回 lootr:lootr_chest 及 chests/naga，直接生成独立箱，不依赖普通木箱自动转换。星光傀儡用原生熄灭事件、initial_pos 和四角熄灭条件，未直接读取私有 hasProtection。烈焰魔比较 BossPhase，安息日使用模组自带进度同款 summoned_entity 与 goety:summon_apostle。娜迦 CHARGE 直接扣盾 5 耐久再自伤并 doDaze，未暴露眩晕 NBT，采用盾耐久变化和邻近受伤交叉判断，耐久附魔或同时受击可能漏判或误判。倒地位置采用四刻近场采样，缺样回到击杀者位置。近场动画无玩家时暂停。真实撞盾、破盾、转阶段、仪式、玩家死亡、击杀、个人开关、视听、帧率及 MSPT 全部待验。
