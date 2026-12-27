# WinterTown（冬日小镇）冒险系统全局策划书

> **文档定位**：面向老板直接审阅的 v0.5+ 冒险系统顶层总蓝图（先定全局骨架、跨系统生态与 5 大标准接口，暂不细扣任务书逐字文案）。  
> **适用基线**：Minecraft `1.20.1` · Forge `47.4.32` · Java 17 · WinterTown `v0.4.0`（分支基线 `main` `12d8203`，已合入 PR #19 全面中文化与任务书重写）。  
> **事实标注铁律**：全文严格区分四类标注——**【仓库实证】**（读取本仓库原文件核实）、**【联网查证】**（来自 CurseForge / Modrinth / GitHub 等公开权威来源）、**【设计方案】**（本策划书提出的机制与接口设计）、**【待客户端实测】**（尚未进游戏实机验证，落地前须过隔离服/客户端门禁）。

---

## 0. 一页看懂执行摘要（TL;DR）

WinterTown 是一座 **3～5 人错峰联机、长期保留主世界** 的温暖雪镇，既有种田、烹饪、机械动力、匠魂与建筑党，也有热爱探索奇观与挑战机制 Boss 的冒险党（【仓库实证】`DESIGN.md`）。经过 v0.4.0 扩容，本包已具备 **95 个锁定模组**、4 大冒险维度（永恒星光、天境、深暗之园、暮色森林）、10 个 YUNG's 结构模组、完整的 `Lootr` 每人独立开箱体系、匠魂 3.11、Relics+Artifacts 饰品树以及 `Create: Numismatics` 统一货币。

但当前冒险体验存在 **三大结构性短板**：
1. **“打完等于白打”的挫败感**：v0.4.0 任务书全书 433 题严格零奖励，地牢与 Boss 掉落尚未与匠魂、机械动力、农夫乐事、货币商店打通，冒险党和生活党各自孤岛化；
2. **中后期缺乏大型机制奇观与终局收官**：现有 16 位实装 Boss 主要集中在前中期，缺少主世界/下界/末地大型地标 Boss 与魔法体系纵深，且暮色森林最终城堡官方尚未完工；
3. **缺少统一的难度阶梯与接入标准**：玩家容易在自由探索中误闯高阶 Boss 房被秒，未来追加新冒险模组也缺乏标准接口。

**本策划书给出的全局解法（一句话总纲）**：  
以 **「软阶梯 + 自由并行」** 为探索骨架、**「YUNG's 全家桶补齐 + 灾变 + 诡厄巫法 + 暮色结局圆梦」** 为六线内容版图、**「轻剧情、重持续正反馈 + 六大系统生态反哺」** 为核心驱动、**「克制而爽快的白名单分层奖励 + 防通胀/防毕业红线」** 为数值护栏，并一次性冻结 **接口 A～E 五大工程与策划标准接口**，让 v0.5.0 / v0.5.1 可以按工单干净拆解给工程与文案团队并行落地（【设计方案】）。

```mermaid
flowchart LR
    P1["软阶梯四星标尺 · 自由并行不锁门"] --> P2["六大冒险线 + 暮色圆梦 + YUNG地牢基底"]
    P2 --> P3["Lootr独立宝箱 + Boss分层掉落 + B00白名单里程碑"]
    P3 --> P4["跨系统生态反哺 · 匠魂/诡厄/饰品/机械/农夫/货币"]
    P4 --> P5["防崩坏护栏 · 绝不白送毕业装 + 货币回收 + 晚到追赶"]
    P5 --> P1
```

---

## 0.1 老板审阅重点拍板清单（3 项高杠杆决策）

在启动 v0.5.0 工程与文案工单前，请老板重点批示以下 **3 项核心取舍**（均已附利弊对比与推荐项）：

| 编号 | 高杠杆决策项 | 选项 A（推荐项） | 选项 B（备选项） | 选项 C（保守项） |
|---|---|---|---|---|
| **决策 1** | **暮色森林最终城堡结局圆梦路线** | **双轨优先实测，保底必达（推荐）**：v0.5.0 隔离服先测同人 DLC `Twilight Endgame`（唯一双平台标准托管、不增维度）；若与暮色 `4.3.2508` 兼容/多人复战全绿则采用，否则无缝切至 **WinterTown 自研数据包圆梦事件** | **纯自研保底（最稳零外部依赖）**：不引入任何同人 DLC，直接用数据包 + `Paxi` + `Lootr` 打造「最终城堡登顶解封 → 暮色残响试炼战 → 暮色王座纪念宝箱」闭环 | **暂维持本体城堡收官**：不补终局战，等未来再议（但玩家爬完最终城堡仍会面对“空楼落差”） |
| **决策 2** | **FTB Quests 奖励规则演进边界** | **白名单受控放开（推荐）**：探索引导章（`G00`/`A01`~`A06`/`L01`~`L05`）**继续保持零奖励**；仅对 **`B00` 首领讨伐节点 + 阶段/图鉴里程碑** 开放白名单奖励（定位罗盘/传送卷轴/限量金币/匠魂模具/装饰奖杯，绝不发毕业神装） | **全书轻度盲盒化**：除 `B00` 外，各章关键节点也发小型随机战利品袋（爽感高，但会大幅增加维护量与刷奖测试成本） | **维持全书绝对零奖励**：所有正反馈 100% 放在世界内 `Lootr` 箱、Boss 掉落与镇口商店，FTB Quests 仅做清单（最简单，但少了一层“打完点亮即领纪念礼”的即时爽感） |
| **决策 3** | **v0.5.0 新增冒险模组上线节奏** | **两期稳步推进（推荐）**：`v0.5.0` 上线 **YUNG's 补齐（末地岛/Extras/Paxi）+《灾变》+《诡厄巫法》本体（配 Patchouli）+ 暮色圆梦 + 战利品/反哺数据包**；`v0.5.1` 视实测负载再补 **`Goety: Cataclysm` 跨线联动** 与可选 `Mowzie's Mobs` | **一步到位全塞入 v0.5.0**：同批打包灾变、诡厄、`Goety: Cataclysm`、`Goety: Revelation` 与 `Mowzie's Mobs`（内容拉满，但内存/Mixin 排查面与数值膨胀风险陡增） | **单线试水**：`v0.5.0` 先只上《灾变》与奖励闭环，《诡厄巫法》延后至 `v0.5.1`（排雷最轻，但魔法反哺链需推迟一轮） |

---

## 1. 仓库基线全景盘点【仓库实证】

本节所有事实均逐一核对自本工作区原文件（分支 `zws520q/wt-adventure-plan`，基线提交 `12d8203`）。

### 1.1 运行环境与核心模组资产

WinterTown 当前采用 **三层增量锁表架构**：`versions.lock.json`（0.2 基线 55 个）+ `alpha/versions.lock.json`（0.3 本地附加 4 个）+ `v04/versions.lock.json`（0.4 扩容 36 个），共计 **95 个独立 JAR**（客户端 92、服务端 88，客户端独有含 `Embeddium`、`Xaero's`、`Simply Tooltips` 等，服务端独有含 `spark`、`Chunky`、`Ready Player Fun`），运行环境锁定 **MC `1.20.1` · Forge `47.4.32` · Java 17**（依据：`MODS.md`、`docs/wintertown/v04-gate.md`、`tools/test_v04.py`）。

| 系统分类 | 已实装核心模组与精确版本 | 现状说明与依据路径 |
|---|---|---|
| **现有冒险四线** | `Eternal Starlight 0.9.2`（永恒星光 Forge 回移版）、`The Aether 1.5.2`（普通天境）、`The Undergarden 0.8.14`（深暗之园）、`The Twilight Forest 4.3.2508`（暮色森林本体） | 四大维度均已写入 FTB 冒险章 `A01`~`A04` 及 `B00` 16 位首领（依据：`alpha/versions.lock.json`、`versions.lock.json`、`v04/versions.lock.json`、`alpha/config/ftbquests/quests/chapters/b00.snbt`） |
| **地形 / 探索 / 寻路 / 开箱** | `Terralith 2.5.4` + `Tectonic 3.0.17` + `Lithostitched 1.4.12`、`Structory 1.3.5`、**YUNG's 系列已装 10 个**（API `4.0.6` + Better Mineshafts/Dungeons/Strongholds/Ocean Monuments/Desert Temples/Jungle Temples/Witch Huts/Nether Fortresses + Bridges）、`Lootr 0.7.35.94`、`Nature's Compass 1.12.0`、`Explorer's Compass 1.4.0`、`Waystones 14.1.21` | **关键发现**：YUNG's 主体已在 0.2 基线落地！`Lootr` 已配置防爆（`blast_resistant=true`）、按玩家随机种子（`randomise_seed=true`）、转换矿车箱与末地鞘翅框（依据：`versions.lock.json`、`server/config/lootr-common.toml`、`server/config/waystones-common.toml`） |
| **锻造与装备** | `Tinkers' Construct 3.11.2.166` + `Mantle 1.11.128`、`Tinkers' Things 1.3.2` + `Json Things 0.9.9`、`Tinkers' Delight 2.0.3`、`Simply Swords 1.70.2`（客户端配 `Simply Tooltips 0.1.5`） | 匠魂 3.11 已原生内置暮色联动（炽铁/骑士金属等）；`v04/wintertown_create` 已以纯净数据包打通 Create 粉碎铁矿入焦黑熔炉，未装高风险 `TCIntegrations`（依据：`v04/versions.lock.json`、`docs/wintertown/v04-gate.md`） |
| **饰品体系** | `Curios API 5.14.1`、`Artifacts 9.5.20`、`Relics 0.8.0.13` + `OctoLib 0.5.0.2`、`Reliquified Artifacts (RAR-Compat) 0.5`、`Majrusz's Accessories 1.5.3` + `Majrusz Library 7.0.8` | 已有 `Artifacts` 已通过 `RAR-Compat` 全面接入 `Relics` 的升级与技能树；`v04/wintertown_create/data/relics/curios/entities/modifier.json` 已统一玩家 Curios 槽位为 7 类（`feet/back/belt/hands/necklace/ring/charm`） |
| **工业与经济** | `Create mc1.20.1-6.0.8`、`Steam 'n' Rails 1.7.4`、`Crafts & Additions 1.3.3`、`Slice & Dice 3.6.0`、`Connected 1.2.4`、`Copycats+ 3.0.10`、`Interiors 0.6.0`、`Central Kitchen 1.5.1`、`Deco 2.0.3`、`Diesel Generators 1.3.12`、`Enchantment Industry 2.5.4c` + `Dragons Plus 1.11.9`、**`Create: Numismatics 1.1.0`**、`Trading Floor 2.0.5` | 唯一货币锁定 `Numismatics`（已排除 MineColonies 与第二货币），所有 Create 拓展严格锁 Create 6.0.8 适配版（依据：`v04/versions.lock.json`、`docs/wintertown/v04-gate.md`） |
| **农耕与生活** | `Farmer's Delight 1.3.4`、`Brewin' And Chewin' 3.2.1`、`Ocean's Delight 1.0.2`、`My Nether's Delight 1.10.4`、`Ecliptic Seasons 0.15.6.2`（配温和四季数据包：全年保底 1.0x 不枯萎、应季 1.35x~1.50x 加速，关闭体温与湿度停种）、`Handcrafted` / `Supplementaries` / `Night Lights` / `Macaw's Furniture` / `Cluttered`、`Construction Wand` / `Building Gadgets 2` | 农业、烹饪与家具生态极其丰满，且已剔除有报错战利品表的 `Cultural Delights`（依据：`docs/wintertown/v04-gate.md`、`server/config/eclipticseasons-common.toml`、`server/WinterTest/datapacks/wintertown/`） |
| **数据包与魔改工具链** | **未安装** `KubeJS`、`CraftTweaker`、`OpenLoader`、`Paxi`；**实际使用**：原生 Minecraft 数据包（`server/WinterTest/datapacks/wintertown/` 与 `v04/wintertown_create/`）+ 受管配置文件（`server/config/*.toml`）+ `Json Things 0.9.9` + Python 校验构建脚本（`tools/pack.py`、`tools/alpha.py`、`tools/v04.py`、`tools/extract_catalog.py`） | **重要架构约束**：本包走“轻量数据驱动 + 零脚本引擎崩溃面”路线，所有新增战利品表与配方联动优先用标准 JSON 数据包实现；建议 v0.5.0 仅补一个轻量全局数据包加载器 **`Paxi`**（YUNG 出品）解决单人新档需手动勾选数据包的问题 |

### 1.2 FTB Quests 现状与 `B00` / 零奖励门禁核实

经核查 `alpha/config/ftbquests/quests/`、`tools/alpha.py` 与 `tools/test_pack.py`，当前任务书（FTB Quests `2001.4.18`）结构极为规整：

- **章节全景（13 章、433 题、907 个唯一 ID）**：
  - 首页：`g00`（总览 · 冬日小镇指南，5 题 + 12 条 `quest_links` 指向其余 12 章首节点）；
  - 分组 1 · 冒险维度与首领（`7000000000000001`）：**`b00`（首领总览 · 十六位实装首领，18 题）**、`a01`（永恒星光，11 题）、`a02`（天境，11 题）、`a03`（深暗之园，8 题）、`a04`（暮色森林，12 题）；
  - 分组 2 · 农事工业与生活（`7000000000000002`）：`l01` 农田与餐桌（12 题）、`l02` 机械工业与货币商店（18 题）、`l03` 建筑与储物（10 题）、`l04` 出行与遗物饰品（10 题）、`l05` 匠魂锻造（10 题）；
  - 分组 3 · 饰品与武器图鉴（`7000000000000003`）：`c01` 饰品全收集（133 题）、`c02` 武器全收集（175 题）。
- **`B00` 现状细节**：共 18 题（1 题总览规则 + 1 题深暗入口 + **16 位已实装首领**：永恒星光 4 位〔守门人、星光傀儡、月藤巨物、永冻〕、天境 3 位〔滑行魔石、武神女王、烈阳巨灵〕、深暗之园 1 位〔遗忆守卫〕、暮色森林 8 位〔娜迦、巫妖、米诺菇、九头蛇、幻影骑士、暮初恶魂、雪怪首领、冰雪女王〕），含 13 条列内连线依赖，全员采用 `consume_items: false` 的战利品持有判定（依据：`b00.snbt`）。
- **现行硬门禁（需在 v0.5.0 演进接口中显式升级）**：
  1. `data.snbt`：`default_reward_team: false`、`default_consume_items: false`、`default_autoclaim_rewards: "disabled"`、`drop_loot_crates: false`；
  2. `tools/alpha.py`（L79-82）与 `tools/test_pack.py`（L157-160）目前硬校验：**除 `b00` 外禁止声明 `dependencies`，全书所有节点禁止声明 `"rewards"` 与 `"can_repeat"`**，且强制验证 149 个历史 ID 归属与 13 张自定义雪景背景图（`WinterTown-Quests-Art`）。

---

## 2. 候选模组 1.20.1 Forge 47.4.32 可用性与兼容性核实【联网查证】

### 2.1 YUNG's 结构优化全家桶：存量盘点、补齐与排除清单

**【仓库实证】**本包 0.2 基线已锁定 `YUNG's API 4.0.6` 与 9 款结构模组（Mineshafts / Dungeons / Strongholds / Ocean Monuments / Desert Temples / Jungle Temples / Witch Huts / Nether Fortresses / Bridges）。**【联网查证】**对其余 YUNG's 家族模组在 MC `1.20.1` Forge 下的逐一核验如下：

| 模组名称 | 现状与 1.20.1 Forge 可用性 | 依赖与来源 | 与本包生态（Terralith / Tectonic / Structory / Lootr）协同评估 | 决策归属 |
|---|---|---|---|---|
| **已有 10 款 YUNG's 模组**（API + 8 地牢 + Bridges） | **【仓库实证】已装**（`versions.lock.json`） | `YUNG's API 1.20-Forge-4.0.6` | 主世界与下界地牢基底已成型，标准箱子原生由 `Lootr` 转为每人独立箱 | **保留巩固** |
| **YUNG's Better End Island** | **【联网查证】可用**（`1.20-Forge-2.0.6`，支持 1.20–1.20.1） | 复用已有 `YUNG's API` · [Modrinth](https://modrinth.com/mod/yungs-better-end-island/version/1.20-Forge-2.0.6) / [CurseForge](https://www.curseforge.com/minecraft/mc-mods/yungs-better-end-island) | 重做末地主岛钟楼与末影龙重召唤体验；使用标准原版容器，与 `Lootr` 无自定义木箱兼容雷区，且不触碰外岛（与灾变废弃堡垒、诡厄终焉终端互不冲突） | **推荐纳入（v0.5.0）** |
| **YUNG's Extras** | **【联网查证】可用**（`1.20-Forge-4.0.3`，支持 1.20–1.20.1） | 复用已有 `YUNG's API` · [Modrinth](https://modrinth.com/mod/yungs-extras/version/1.20-Forge-4.0.3) / [CurseForge](https://www.curseforge.com/minecraft/mc-mods/yungs-extras) | 补充沙漠井/方尖碑、沼泽小屋等微型地表奇观，与 `Structory 1.3.5` 互补且体积轻量，不挤压城镇平地 | **推荐纳入（v0.5.0）** |
| **Paxi**（YUNG 出品全局包加载器） | **【联网查证】可用**（`1.20-Forge-4.0`，支持 1.20–1.20.1） | 复用已有 `YUNG's API` · [Modrinth](https://modrinth.com/mod/paxi/version/1.20-Forge-4.0) / [CurseForge](https://www.curseforge.com/minecraft/mc-mods/paxi) | **工程利器**：把 `wintertown`、`wintertown_create` 以及 v0.5.0 新增的冒险战利品/暮色圆梦数据包放入 `config/paxi/datapacks`，新建单人/多人档自动加载零漏挂 | **推荐纳入（v0.5.0）** |
| **YUNG's Cave Biomes** | **【联网查证】可用但有额外代价**（`1.20.1-Forge-2.0.5`） | 需 `YUNG's API` + **强制新增 `TerraBlender`** · [Modrinth](https://modrinth.com/mod/yungs-cave-biomes/version/1.20.1-Forge-2.0.5) | 新增冰霜/失落两类洞穴群系，虽可与 `Terralith` 共存，但会引入 `TerraBlender` 世界生成注册层，且与 `Terralith` 原有地下群系存在过渡重叠与区块生成开销 | **暂缓观察**（不入 v0.5.0） |
| **YUNG's Better Caves** | **【联网查证】无 1.20.1 官方版**（停更于 1.16.5） | 1.18 洞穴更新后原架构退役 · [CurseForge](https://www.curseforge.com/minecraft/mc-mods/yungs-better-caves) | 1.18+ 原版噪声洞穴已取代其功能，切勿混装旧版或来路不明搬运包 | **明确排除** |
| **YUNG's Better Portals** | **【联网查证】无 1.20.1 官方版**（冻结于 1.16.5） | 无 1.20.1 Forge 官方发布 · [CurseForge](https://www.curseforge.com/minecraft/mc-mods/yungs-better-portals) | 官方已停止向 1.20.1 移植 | **明确排除** |

### 2.2 《灾变》（L_Ender's Cataclysm）深度核查【联网查证】

- **版本与依赖**：1.20.1 Forge 持续活跃维护（CurseForge `lendercataclysm` 3.x 系列如 `3.16`/`3.28`/`3.31` 及对应 1.20.1 构建，来源：[CurseForge · L_Ender's Cataclysm](https://www.curseforge.com/minecraft/mc-mods/lendercataclysm)、[CurseForge · Lionfish API](https://www.curseforge.com/minecraft/mc-mods/lionfish-api)）。
  - **必装前置**：**`Lionfish API`**（必须与所选 Cataclysm 小版本严格配对，否则触发 `NoClassDefFoundError`）+ **`Curios API`**（【仓库实证】本包已装 `5.14.1`）。
  - **排雷提示**：较早期的 1.20.1 攻略常提及依赖 `Citadel` 或 `GeckoLib`，新版本已重构为独立 `Lionfish API`，实际锁表时以目标 JAR 内 `META-INF/mods.toml` 为唯一准绳。
- **1.20.1 实装 8 大核心 Boss、结构与多人复战机制**：

| 序号 | Boss（中 / 英） | 所在维度与大型奇观结构 | 寻路工具 | 多人重复召唤 / 复战机制 |
|---|---|---|---|---|
| 1 | 末影守卫（Ender Guardian） | 末地外岛 · 废弃堡垒（Ruined Citadel） | 虚空之眼（Void Eye） | 战败掉落/留下 **Boss 重生器（Boss Respawner）**，持对应之眼右键复战 |
| 2 | 下界合金巨兽（Netherite Monstrosity） | 下界 · 灵魂锻炉（Soul Black Smith） | 巨兽之眼（Monstrous Eye） | 支持 Boss 重生器复战，亦可在新区块寻找同结构 |
| 3 | 远古遗魂（Ancient Remnant） | 主世界沙漠 · 诅咒金字塔（Cursed Pyramid） | 沙漠之眼（Desert Eye） | 沙丘圣殿内觉醒；支持 Boss 重生器复战 |
| 4 | 先驱者（The Harbinger） | 主世界地下 · 远古工厂（Ancient Factory） | 机械之眼（Mech Eye） | 消耗下界之星激活，支持 Boss 重生器复战 |
| 5 | 烈焰魔（Ignis） | 下界 · 烈焰竞技场（Burning Arena） | 烈焰之眼（Flame Eye） | 向 **烈焰祭坛（Altar of Fire）** 投入燃烧灰烬（Burning Ashes）反复召唤 |
| 6 | 利维坦（The Leviathan） | 主世界深海 · 沉没之城（Sunken City） | 深渊之眼（Abyss Eye） | 向 **深渊祭坛（Altar of Abyss）** 投入深渊祭品（Abyssal Sacrifice）反复召唤 |
| 7 | 咒翼灵骸（Maledictus） | 主世界雪原 · 霜冻监狱（Frosted Prison） | 诅咒之眼（Cursed Eye） | 封印之门后诅咒墓碑唤醒，含狂怒值与穿透常规附魔的横扫机制；支持复战配置 |
| 8 | 斯库拉（Scylla） | 主世界暖海高空 · 卫城（Acropolis） | 风暴之眼（Storm Eye） | “Howling Storm”更新加入 1.20.1+，多血条风暴/雷矛阶段战；支持 Boss 重生器配置 |

- **协同与数值风控注意点**：
  1. **与 `Lootr` 协同**：Cataclysm 建筑内绝大多数原版容器会被 `Lootr` 自动转为每人独立箱；若部分建筑存在特殊容器或需要向地牢箱补充 WinterTown 生态资源，通过统一数据包战利品表接口（接口 B）处理，**【待客户端实测】**逐结构核验箱子转换率。
  2. **与 `Terralith + Tectonic` 地形协同**：Cataclysm 建筑体量巨大（尤其沉没之城、卫城、诅咒金字塔），且不会回填已探索区块；建议在 `server/config/` 保持城镇出生点外圈扩展探索，用 `Explorer's Compass` + 各类寻路之眼引导至新区块，并在隔离服实测有无浮空/截断异常（**【待客户端实测】**）。
  3. **数值曲线护栏**：Cataclysm 终局武器/护甲强度远超原版与暮色，必须把它明确定位在 **★★★ 后期～★★★★ 终局**，且通过配置检查 `bossGriefing` / 单次最大承伤上限（Damage Cap），避免在 5 人围殴下秒杀或把地牢炸成虚空。

### 2.3 《诡厄巫法》（Goety - The Dark Arts）深度核查【联网查证】

- **版本、许可与依赖**：1.20.1 Forge 活跃维护（作者 Polarice3，**MIT 许可**，Modrinth/CurseForge 双端标准分发，2.5.5x～2.5.6x 系列如 `2.5.61.1`/`2.5.62.0`，来源：[Modrinth · Goety](https://modrinth.com/mod/goety)、[CurseForge · Goety](https://www.curseforge.com/minecraft/mc-mods/goety)）。
  - **硬前置**：`Curios API`（【仓库实证】已装 `5.14.1`）。
  - **强推荐可选前置**：**`Patchouli`**（`mods.toml` 中为 `mandatory=false`，但装了才能合成并阅读核心教程书 *《黑书》（The Black Book）*；且能顺带释放本包已装 `Building Gadgets 2` 原手册，只需确认过滤规则同步清理）。
- **1.20.1 实装 Boss 与事件体系**：
  - **高阶袭击与野外精英**：**大臣（Minister）**（玩家灵魂能量 ≥ 7,500 且触发高不祥之兆袭击时登场，掉落不祥之球）、**敌对红石傀儡（Hostile Redstone Golem）** 等。
  - **四大核心 Boss**：
    1. **维齐尔（Vizier）**：林地府邸内阅读黑暗卷轴（Dark Scroll）召唤，掉落核心进阶物 **灵魂红宝石（Ruby of Souls）**；
    2. **使徒（Apostle）**：暗黑祭坛安息日仪式（Sabbath Ritual）召唤（强烈引导至下界挑战），多阶段箭雨/龙卷风/暗黑法术战，掉落 **邪秽之血（Unholy Blood）**，开启巫妖化（Lichdom）与终局黑魔法；
    3. **红石巨兽（Redstone Monstrosity）**：末地城获取终焉卷轴（Terminus Scroll）并构筑巨型红石模具 + 注入海量灵魂能量唤醒（致敬 Minecraft Dungeons，亦支持构筑己方构装体）；
    4. **末影守望者（Ender Keeper）**：末地终焉终端（Final Terminal）顶部虚空神殿（Void Shrine）消耗 4 枚虚空碎片等材料激活的终局虚空 Boss，掉落无名法杖核心素材。
- **核心玩法循环**：战斗/探索收集 **灵魂能量（Soul Energy）** → 存入随身图腾或家里方舟（Totem / Arca）→ 打造聚晶（Focus）插法杖施法 + 搭建特定环境仪式祭坛（锻造/死灵/风暴/安息日等）→ 制作法袍、魔法道具与构装/亡灵仆从，形成一条**完全独立于近战/工匠的“暗黑法师 + 召唤师”成长线**。
- **联机防破坏与防数值膨胀四道锁（必配 `goety-*.toml`）**：
  1. **防拆家锁**：严禁靠全局 `/gamerule mobGriefing false` 一刀切（会弄坏村民繁殖与部分农事）；必须在 `goety-mobs.toml` / `goety-spells.toml` 中**单独关闭破坏性法术与 Boss 炸地形开关**，并在任务指引里明确建议“使徒只在下界或远离小镇 1000 格外召唤”。
  2. **防卡服锁**：在配置中严格限制单个玩家可同时召唤的**仆从/亡灵军团数量上限**（例如常规召唤物上限 8～12 只，大型构装体上限 1～2 只），杜绝 5 名玩家同屏召 100 只骷髅拖垮服务端 MSPT。
  3. **防通胀锁**：审慎调整巫妖化（Lichdom）负面代价（保留阳光灼伤/无法常规进食等特色限制）与高阶法术冷却/灵魂能耗，确保法师与匠魂战士、弓箭手处于同一战力梯队。
  4. **防干扰锁**：关闭高灵魂能量自动触发的“强侵入家园型”随机袭击/诅咒事件，严格守住 `DESIGN.md` 第 22 项 **“家园永远安全、绝不因某位高进度队友连累家门口刷怪”** 底线。
- **子扩展评估结论**：
  - **`Goety: Cataclysm`**（【联网查证】1.20.1 Forge 可用，Modrinth/CF 托管，依赖 Goety + Cataclysm + Lionfish API + Curios）：把灾变 Boss 素材与诡厄巫法的仆从/聚晶体系打通，天然契合跨系统反哺，**推荐列为 v0.5.1 可选联动项**（须在 v0.5.0 本体稳定后接入并限制灾变系仆从上限）。
  - **`Goety: Revelation`**（【联网查证】1.20.1 Forge 可用，CurseForge 托管）：在使徒之上再加超级 Boss **亚巴顿（Apollyon，560+ HP 多阶段）** 与超规格终局饰品，主要面向高压超数值大包，**建议暂缓至 v0.6+ 观察期**，避免 v0.5.0 数值天花板失控。

### 2.4 暮色森林最终城堡结局圆梦：同人 DLC 实查 + 自研保底双轨方案

暮色森林官方在 1.20.1（本包锁 `4.3.2508`）仍未完工最终城堡终局 Boss（`plateau_boss` 仅为未完工占位，【仓库实证】`docs/wintertown/v04-gate.md` 与 `docs/wintertown/adventure/A04.md`）。

#### 轨道一：1.20.1 Forge 同人结局 DLC 联网实查对比【联网查证】

| 候选同人 DLC | 1.20.1 Forge 可用文件与来源 | 核心内容 | 依赖 / 许可 / 维护状态 | 综合评估与风险 |
|---|---|---|---|---|
| **Twilight Endgame**（MrFazCraft / FazBrick Studios） | **有**（`TwilightEndgame-1.0.0-1.20.1.jar`，[Modrinth](https://modrinth.com/mod/twilight-endgame) / [CurseForge](https://www.curseforge.com/minecraft/mc-mods/twilight-endgame)） | 在最终城堡顶层加入多阶段 Boss **大地统治者（Ruler of the Land）**（近战/魔法/雷电/天气变化）、专属奖杯、武器与进度 | 依赖暮色本体 · **ARR 许可**（仅限 CF/Modrinth 引用，不可直接搬运 JAR）· 版本尚在 `1.0.0` 初期 | **同人 DLC 第一顺位候选**：唯一双平台托管、不额外新增维度、无需手改刷怪笼命令；但仍需隔离实测与 `4.3.2508` 兼容性及多人复战（**【待客户端实测】**） |
| **Twilight Forest Final Boss（原版 D_Angry_Modder / 重制版 LShiftLess）** | **有**（原版 `1.2.0-forge-1.20.1`；重制版 `v2.0.2 + TF 4.3.1893 + MC 1.20.1`，[CurseForge](https://www.curseforge.com/minecraft/mc-mods/twilight-forest-final-boss)） | 加入最终城堡 Boss **城堡守护者（Castle Keeper）**与湮灭魔方合成材料 | 需 `Twilight Forest` + `GeckoLib`；原版由 MCreator 制作且需额外装 `TwilightTweaks` 手配命令；重制版 1.20.1 标称绑 `4.3.1893`，重心已转 1.21.1 NeoForge | **不推荐纳入**：新增 `GeckoLib` 依赖、版本绑定落后于本包 `4.3.2508`、MCreator/刷怪笼链路脆弱 |
| **暮色森林：终焉**（中文社区非官方附加） | **有**（MCMOD `26985`，1.4.2，【仓库实证】`docs/wintertown/adventure/A04.md` 已记录） | 高原首领 + 地下室天启魔方 + 蓝塔日升月落 + 「入口」维度终局机械战 | 依赖暮色本体 · **未上 Modrinth/CF 标准分发链** · 许可未明 · 额外新增「入口」维度、含方块破坏与洪水 | **明确排除**：违背 WinterTown 简洁分发许可与防地形破坏原则 |

> **同人 DLC 评估结论**：1.20.1 Forge 上确实存在真实可用的同人结局模组，但**没有一款达到“官方级零风险免测直装”的标准**。因此，WinterTown 必须采取 **「首选隔离实测 `Twilight Endgame` + 无论成败皆备好自研圆梦保底方案」的双轨策略**。

#### 轨道二：WinterTown 自研「暮色王冠 · 最终城堡圆梦」保底方案【设计方案】

依托本包 **原生数据包 + `Paxi` 自动加载 + `Lootr` + FTB Quests + 已装模组资源（零新增崩溃面、100% 可联机复战、绝不毁城堡）**，设计四步闭环：

```mermaid
flowchart LR
    S1["1. 常规推进 · 击败九头蛇/暮初恶魂/冰雪女王"] --> S2["2. 登顶解封 · 巨人镐挖巨型黑曜石 + 余烬之灯烧开荆棘"]
    S2 --> S3["3. 城堡屋顶祭坛 · 交互触发暮色残响终局试炼战"]
    S3 --> S4["4. 圆梦结算 · 全服金色贺报 + Lootr暮色王座宝箱 + B00王冠徽章"]
```

1. **登顶解封条件**：完全尊重暮色本体经典旅程——击败三路终阶首领驱散酸雨 → 登云取巨人镐 → 挖开巨型黑曜石获余烬之灯 → 烧开荆棘登上最终城堡顶层祭坛（粉红符文屋顶）。
2. **终局试炼机制（支持多人重复挑战）**：
   - 玩家在最终城堡屋顶交互触发（通过数据包进度/函数或简易祭坛投掷信物，如 1 枚不消耗的余烬之灯认证 + 1 颗唤醒催化剂，确保不破坏原有城堡建筑）；
   - 召唤定制命名的 **「暮色残响 · 高原王座守卫」**（通过数据包/NBT 强化血量、抗性、自定义装备与两段召唤波次，可选联动灾变/暮色特效视觉，绝不开启方块破坏）；
   - 任何晚到队友只要登顶皆可重新激活试炼，绝不存在“第一队打完城堡变空壳”的遗憾。
3. **圆梦战利品与纪念闭环**：
   - 击败后自动触发全服贺报、点亮专属原版进度 `wintertown:twilight_crown`，并在祭坛中央生成 **`Lootr` 独立「暮色王座纪念宝箱」**（每位参战/登顶玩家都能打开一份专属礼盒）：
     - 专属纪念冠饰/称号物品（高颜值陈列品，可摆在小镇市政广场）；
     - 1 份 **「暮色锻造核心」**（反哺匠魂：用于熔铸高阶暮色合金强化）+ **「诡厄星辉残页」**（反哺诡厄巫法仪式素材）；
     - 适量 `Numismatics` 纪念金币 + 点亮 `B00` 暮色列最底端 **「暮色圆梦 · 终焉王冠」** 终结节点。

---

## 3. 标杆冒险整合包调研与可移植设计铁律【联网查证】

本次重点调研了 5 款在 1.20.1 / 现代版本中口碑突出的标杆整合包——**Prominence II (Hasturian Era)**、**Integrated MC**、**All the Mods 9 (ATM9)**、**DawnCraft** 与 **Cisco's Fantasy Medieval RPG**，重点拆解它们在 **Boss 战利品、分层奖励、联机分配与防数值崩坏** 上的成败经验：

| 标杆整合包 | 核心成熟做法（值得学） | 暴露出的痛点/反面教训（必须避开） |
|---|---|---|
| **Integrated MC** | 把 **结构探索（Lootr）+ 机械动力（Create）+ 魔法** 深度粘合，地牢箱与 Boss 掉落直接产出生活/工业线的稀缺零件与蓝图，探索党与基建党天然互补 | 厨房水槽式跨模组组合过多时，若缺少统一数值标尺，容易出现局部超模组合 |
| **Prominence II** | **“材料化 Boss 奖励”典范**：Boss 不直接白送一步到位的毕业神剑，而是掉落核心锻造组件（如 Molten Core），必须带回特定锻炉加工合成，拉长正反馈曲线 | 硬锁等级上限 + 强绑定主线剧情在错峰休闲服里会有“被推着上班”的束缚感 |
| **All the Mods 9 (ATM9)** | 运用 **FTB Quests 分层 Reward Tables**（普通/稀有/史诗/传奇战利品袋）提供高频小爽点，同时把真正破坏平衡的终局神器留在高阶制造链而非任务白送 | 若战利品袋池子塞入高阶模组成品装备，容易导致新手前期欧皇一发毕业 |
| **DawnCraft** | Boss 掉落专属“眼睛/信物”给予清晰的下一站探索锚点，Boss 战强调机制与观察而非纯站桩拼数值 | **两大联机大坑**：① 过死的主线硬锁卡死自由探索；② 默认击杀判定只认最后一击，多人合打经常出现“队友没算过” |
| **Cisco's RPG** | 通过装备+附魔+饰品/技能的 **构筑组合** 提供深度，而非靠单件武器数值滚雪球 | 全局怪物随距离/进度暴力增血增伤，极易导致新手或晚加入队友出门即被秒 |

### 提炼 5 条直接移植到 WinterTown 的设计铁律【设计方案】

1. **铁律 1 · “核心素材 > 毕业成品”（源自 Prominence II + Integrated MC）**：Boss 与高阶战利品箱优先产出 **锻造核心、稀有模具、仪式触媒、高阶食材、饰品强化源与纪念战利品**，逼着战利品流回匠魂熔炉、诡厄祭坛、农夫灶台与机械工厂再加工——**打怪的爽感顺手养活了全镇产业**。
2. **铁律 2 · “分层池严格封顶”（源自 ATM9）**：战利品箱与 FTB 里程碑按 ★～★★★★ 严守各阶价值天花板；低阶箱绝对不出现高阶武器，任务奖励绝对不发放能跨阶秒杀的成品神装。
3. **铁律 3 · “软星级指引，绝不硬锁门”（反制 DawnCraft 痛点）**：所有维度传送门与野外奇观始终自由开放；用星级标识、备战标尺与软提示防误撞，但绝不用强制任务锁或全局等级上限卡死晚到队友。
4. **铁律 4 · “人人有份 + 持有不消耗 + 可复战”（反制 DawnCraft 联机痛点）**：地牢全靠 `Lootr` 一人一份；任务书 `B00` 坚持 `consume_items: false` 战利品持有判定（配合原模组进度），绝不单靠“最后一击”；全部主 Boss 必须明确标出可重复召唤/异地寻址路径。
5. **铁律 5 · “家园恒温安全，危险留在异界与深窟”（反制 Cisco's 误伤痛点）**：严格遵守 `DESIGN.md` 第 22 项，绝不引入“有人打了终局 Boss 就给全服家门口僵尸翻倍血量”的动态难度机制。

---

## 4. 全局设计骨架（紧扣 5 大核心设计原则）【设计方案】

### 4.1 推进骨架：软阶梯（★～★★★★）+ 自由并行

- **零硬锁承诺**：主世界奇观、永恒星光、天境、深暗之园、暮色森林、下界、末地均按原模组常规入口自由进入，绝不加额外锁门脚本。
- **四阶星级参照标尺**（写在 `G00` / `B00` 显眼位置作为“软预警”）：

| 阶位 | 冒险定位 | 推荐装备与护甲底线 | 推荐血量 / 饰品 / 战前大餐 | 团队容错与死亡应对 |
|---|---|---|---|---|
| **★ 前期（启程阶）** | 主世界 YUNG's 常规地牢、守门人切磋、天境青铜、暮色娜迦/巫妖 | 铁套～钻石套；盾牌必备；匠魂 T1~T2 工具/武器 | 20 HP；1~2 件初阶 Relics/Artifacts；常规农夫乐事料理（提供舒适/滋养） | 1 人即可轻松开荒；失误撤退成本极低 |
| **★★ 中期（开拓阶）** | YUNG's 海洋/沙漠/下界要塞、永恒星光（傀儡/永冻）、天境白银、深暗之园、暮色三路、诡厄维齐尔 | 附魔钻石套 / 匠魂钴与初阶合金 / 暮色娜迦与骑士套；基础抗火/盾反意识 | 20~24 HP；3~4 件升级中 Relics；Brewin' And Chewin' 饮品 + Ocean's/Nether's 进阶料理 | 1~2 人稳过；推荐带 `Waystones` 返程卷轴与床 |
| **★★★ 后期（远征阶）** | YUNG's 末地主岛末影龙、永恒星光月藤巨物、天境黄金、暮色高原与圆梦终章、灾变前中段（末影守卫/下界合金巨兽/远古遗魂/先驱者）、诡厄使徒 | 下界合金套 / 匠魂玛玉灵·赫菲斯托斯青铜·遗忆金属 / Simply Swords 独特兵器 / 诡厄高阶法袍 | 24+ HP（含饰品/食物增益）；满编 Curios 7 槽成套配装；农夫满级盛宴大餐 + 抗性药水 | 推荐 2~3 人组队分工（坦/输出/诡厄召唤辅助），单人需熟机制 |
| **★★★★ 终局（灾厄阶）** | 灾变终局四天王（烈焰魔 / 利维坦 / 咒翼灵骸 / 斯库拉）、诡厄终局（红石巨兽 / 末影守望者） | 全附魔下界合金或灾变/星光虚素/匠魂顶配不毁构筑 + 高级强化饰品 + 完整药水/料理体系 | 顶配饰品词条 + 盛宴级食物 + 图腾/回血手段；诡厄法师需充足方舟灵魂能量储备 | 强烈推荐 3~5 人冬日小镇全员远征团建，主打高燃机制协作！ |

### 4.2 驱动哲学：轻剧情，重持续正反馈 + 六大跨系统生态反哺闭环

WinterTown 不靠冗长文字剧情绑架玩家，而是主打 **“出门总能撞见新奇观 + 每次开箱/打完 Boss 都能把实打实的好东西带回小镇升级家园与装备”**。

```mermaid
flowchart TD
    ADV["冒险核心 · 六大Boss线 + YUNG地牢 + 暮色圆梦"]

    ADV -->|"Boss矿材 / 合金核心 / 锻造模具"| TC["匠魂锻造 · 熔炉合金与高阶强化"]
    ADV -->|"灵魂能量 / 暗黑卷轴 / 仪式触媒"| GO["诡厄巫法 · 法术聚晶与召唤仪式"]
    ADV -->|"Lootr独立遗物 / 升级经验源"| RA["Relics & Artifacts · 饰品收集与升星"]
    ADV -->|"稀缺工业矿产 / 自动化蓝图零件"| CR["机械动力 · 工业流水线与附魔工厂"]
    ADV -->|"异界稀有食材 / 特色香料与酒曲"| FD["农夫乐事 · 战前大餐与酿酒盛宴"]
    ADV -->|"悬赏赏金 / 讨伐纪念金币"| NU["Create Numismatics · 镇口统一货币商店"]

    TC -->|"3x3工程工具 + 破盾高伤神兵"| ADV
    GO -->|"群体辅助法术 + 构装仆从抗伤"| ADV
    RA -->|"机动位移 / 吸血 / 减伤配装"| ADV
    CR -->|"批量弹药 / 液态经验附魔 / 铁路补给"| ADV
    FD -->|"高饱和滋养 + 舒适回血战前Buff"| ADV
    NU -->|"购买定位罗盘 / 传送便利 / 队友产出的补给"| ADV
```

**让 3～5 名偏好不同的队友真正“互相需要”**：
- **战斗冒险党** 带回深暗/星光/灾变稀缺矿核、诡厄卷轴、异界食材与高阶奖杯；
- **铁匠与法师党**（匠魂 + 诡厄）把战利品锻造成不毁神兵与高阶法杖，反哺下一次远征；
- **农夫与大厨党**（农夫乐事 + 酿酒 + 海洋/下界拓展）用镇内收成与冒险稀有食材做出战前盛宴大餐，挂进 `Numismatics` 售货机赚金币；
- **工业与建筑党**（Create 6.0.8 + 铁路 + 家具）把铁路修到冒险据点、用液态经验工厂帮全队附魔、用小镇金币买奇观建材与装饰奖杯装点雪镇广场。

### 4.3 “克制而爽快”的分层奖励机制与防崩坏红线

#### 三层正反馈奖励结构（互不重叠，各司其职）

1. **第一层 · 世界内探索正反馈（`Lootr` 独立战利品箱）**
   - 覆盖 YUNG's 全部主世界/下界/末地结构 + 异界地牢 + 灾变奇观；
   - **每人一份、按人随机种子**（【仓库实证】`lootr-common.toml` 已配 `randomise_seed = true`、`blast_resistant = true`），晚到队友一样开满箱。
2. **第二层 · Boss 击败核心掉落（原模组掉落 + 数据包微调补充）**
   - 保留原模组标志性战利品（奖杯、钥匙、核心武器/核心材料），并通过数据包补充跨系统反哺素材（如匠魂强化材料/模具、诡厄仪式素材、异界食材、`Numismatics` 货币袋），**消灭“打完只掉一把用不上的垃圾武器”的空虚感**。
3. **第三层 · FTB Quests `B00` 里程碑受控减负奖励（白名单制）**
   - **绝不污染探索引导章**（`G00` / `A01`~`A06` / `L01`~`L05` 仍保持清爽零奖励）；
   - 仅在 **`B00` Boss 节点与阶段/图鉴里程碑** 发放 **“减负便利 + 货币 + 荣誉装饰”** 三类克制奖励：
     - **探索减负类**：定位线索/寻路之眼材料、Waystones 传送卷轴或经验瓶、火把/补给包；
     - **经济流通类**：按阶位分档的 `Create: Numismatics` 货币（见下表上限）；
     - **纪念与锻造辅助类**：匠魂基础模具/强化槽材料、可摆放的纪念徽章/建材，**严禁发毕业级武器/护甲/无敌饰品**。

#### 防崩坏四条红线（数值护栏 + 反通胀 + 联机公平）

| 红线类型 | 硬性规则 | 落地抓手 |
|---|---|---|
| **红线 1 · 绝不白送毕业神器** | ★ 阶奖励上限 = 铁/金/基础便利品；★★ 阶上限 = 钻石级消耗品/中阶模具/中额货币；★★★ 阶上限 = 下界合金碎片级材料/高阶催化剂（不直接给成品神装）；★★★★ 阶上限 = 荣誉纪念品/高阶锻造核心/大额纪念币 | `tools/alpha.py` 新增白名单物品校验，任何成品神器 ID 出现在 FTB 奖励中直接 CI 报错拦截 |
| **红线 2 · Numismatics 反通胀回收口** | 防止 5 人刷 Boss 导致全服金币贬值：设置明确的高价值 **货币消耗水池（Gold Sinks）** | ① 镇口系统/玩家商铺高消耗补给（稀有建筑建材、家具目录、装饰灯具）；② **Boss 复战催化剂/寻路之眼组件** 可用货币兑换省去跑图枯燥；③ Waystones 跨维/远距便利消耗与饰品重铸/经验瓶采购；④ 严禁系统商店无限收购圆石/铁锭等可机械动力全自动量产的物品 |
| **红线 3 · 多人重复挑战与人人有份** | 绝不因“先遣队打完”导致晚到队友看空房子或拿不到钥匙 | ① `Lootr` 保底地牢箱每人一份；② 永恒星光保护刷怪笼、灾变利用 Boss Respawner / 祭坛、诡厄可反复开仪式、暮色圆梦支持重复开启、天境/暮色本体支持异地新地牢 + `B00` 持有不消耗机制 |
| **红线 4 · 晚到队友优雅追赶** | 晚入服 2 周的队友无需刷 30 小时旧地牢才能跟大部队打团 | ① 队友可通过 `Numismatics` 商店/公共仓库借用或交易中阶过渡装（匠魂工具与饰品均可流转）；② 不设任何强制前置锁门，晚到者可直接跟团参战并同步领取属于自己的个人 `B00` 里程碑与 `Lootr` 宝箱 |

---

## 5. 五大标准接口预留（工程与策划交接蓝图）【设计方案】

> 本节直接定义后续落地 v0.5.0 / v0.5.1 的 **5 套标准契约**。工程团队与文案策划团队只需各自按接口开发，互不返工。

### 接口 A：四阶难度与数值参照全景表（覆盖 6 大冒险线 + 暮色结局 + 末地重制）

以下覆盖本包 **全部已核实 31 位核心 Boss / 精英节点**（现有 16 位【仓库实证】+ 原版末影龙重制 1 位 + 灾变 8 位【联网查证】+ 诡厄 4 主 Boss 与 1 袭击精英【联网查证】+ 暮色结局 1 位【设计方案/待测】）：

| 冒险线 | Boss / 节点名称 | 推荐星级 | 建议战力门槛（护甲 / 武器 / 机制要点） | 多人复战方式 | `B00` 建议判定（不消耗） |
|---|---|---|---|---|---|
| **永恒星光** | 守门人（Gatekeeper） | ★ | 铁套 + 盾牌；主世界遗迹非致命切磋 | 对话复战（切勿请离） | 持有 `eternal_starlight:orb_of_prophecy` |
| **永恒星光** | 星光傀儡（Starlight Golem） | ★★ | 附魔铁/钻套 + 弓；熄灭大厅能量方块破无敌 | 保留刷怪笼复刷 | 持有 `eternal_starlight:oxidized_golem_steel_ingot` |
| **永恒星光** | 永冻（Permafrost） | ★★ | 附魔钻套 + 远程；躲寒气与冰云 | 保留刷怪笼/新锻造厂 | 持有 `eternal_starlight:coldsnap` |
| **永恒星光** | 月藤巨物（Lunar Monstrosity） | ★★★ | 高附魔钻/合金套 + 打火石 + 盾；点火破减伤、撕咬举盾反震 | 保留刷怪笼/新花园 | 持有 `eternal_starlight:moonring_bow` |
| **普通天境** | 滑行魔石（Slider） | ★ | 铁套 + 镐类武器（免疫剑弓） | 新青铜地牢 | 持有 `aether:bronze_dungeon_key` |
| **普通天境** | 武神女王（Valkyrie Queen） | ★★ | 附魔钻套 + 盾 + 10 胜利奖牌；躲瞬移与雷球 | 新白银地牢 | 持有 `aether:silver_dungeon_key` |
| **普通天境** | 烈阳巨灵（Sun Spirit） | ★★★ | 钻/合金套；反弹第 5 发冰结球破防 | 新黄金地牢 | 持有 `aether:gold_dungeon_key` |
| **深暗之园** | 遗忆守卫（Forgotten Guardian） | ★★ | 钻套 + 近战武器 + 盾（免疫远程，背靠墙防击退） | 新下僻巢穴 | 持有 `undergarden:forgotten_nugget` |
| **暮色森林** | 娜迦（Naga） | ★ | 铁套 + 盾；举盾撞晕 | 新娜迦庭院 | 持有 `twilightforest:naga_trophy` |
| **暮色森林** | 巫妖（Lich） | ★ | 铁/钻套；反弹青绿球破 5 盾 | 新巫妖塔 | 持有 `twilightforest:lich_trophy` |
| **暮色森林** | 米诺菇（Minoshroom） | ★★ | 钻套；击杀后必吃牛头人沙拉酱肉 | 新牛头人迷宫 | 持有 `twilightforest:minoshroom_trophy` |
| **暮色森林** | 幻影骑士（Knight Phantom） | ★★ | 钻套 + 任意奖杯开门；逐个击破发光实体 | 新哥布林要塞 | 持有 `twilightforest:knight_phantom_trophy` |
| **暮色森林** | 雪怪首领（Alpha Yeti） | ★★ | 钻套 + 远程；等跺脚疲惫发蓝猛攻 | 新雪怪巢穴 | 持有 `twilightforest:alpha_yeti_trophy` |
| **暮色森林** | 九头蛇（Hydra） | ★★ | 钻套 + 抗火药水；打张嘴口腔并反火焰弹 | 新火焰沼泽 | 持有 `twilightforest:hydra_trophy` |
| **暮色森林** | 暮初恶魂（Ur-Ghast） | ★★ | 钻套 + 弓；杀小恶灵给恶魂陷阱充能拉下本体 | 新幽冥高塔 | 持有 `twilightforest:ur_ghast_trophy` |
| **暮色森林** | 冰雪女王（Snow Queen） | ★★★ | 附魔钻/合金套；避脚下浮冰打上半身 | 新极光宫殿 | 持有 `twilightforest:snow_queen_trophy` |
| **暮色结局** | **最终城堡圆梦终战**（`Twilight Endgame` 大地统治者 或 自研「暮色残响」） | ★★★ | 高附魔合金/匠魂三阶套 + 盛宴大餐 + 团队配合 | 屋顶祭坛/DLC 复战机制 | 原版进度 `wintertown:twilight_crown` 或 专属圆梦信物（双轨择一） |
| **末地重制** | 末影龙（YUNG's Better End Island 重制） | ★★★ | 附魔钻/合金套 + 缓降 + 弓；适配新钟楼水晶布局 | 4 末地水晶原版复召 | 持有龙蛋/龙息或原版击杀进度 |
| **灾变** | 末影守卫（Ender Guardian） | ★★★ | 合金套/匠魂三阶 + 高机动饰品；躲震地与黑洞 | Boss 重生器 + 虚空之眼 | 持有专属战利品 / 进度（以实装注册表核准 ID） |
| **灾变** | 下界合金巨兽（Netherite Monstrosity） | ★★★ | 合金套 + 抗火；控熔岩池与重锤拍击 | Boss 重生器 + 巨兽之眼 | 同上（实装后用 `extract_catalog.py` 锁定精确 ID） |
| **灾变** | 远古遗魂（Ancient Remnant） | ★★★ | 合金套 + 远程/盾反；避地震与沙暴冲锋 | Boss 重生器 + 沙漠之眼 | 同上 |
| **灾变** | 先驱者（The Harbinger） | ★★★ | 合金套 + 远程破盾；躲激光扫射与导弹 | 下界之星 / Boss 重生器 | 同上 |
| **灾变** | 烈焰魔（Ignis） | ★★★★ | 顶配合金/匠魂不毁套 + 强力回血大餐 + 盾反护甲削减机制 | 烈焰祭坛 + 燃烧灰烬 | 同上 |
| **灾变** | 利维坦（The Leviathan） | ★★★★ | 顶配水下呼吸/深海机动饰品 + 团队分工；躲深渊射线 | 深渊祭坛 + 深渊祭品 | 同上 |
| **灾变** | 咒翼灵骸（Maledictus） | ★★★★ | 顶配高血量/减伤饰品（规避穿甲横扫）+ 狂怒期拉扯 | 复战机制 / 新霜冻监狱 | 同上 |
| **灾变** | 斯库拉（Scylla） | ★★★★ | 顶配机动 + 抗雷/远程输出；应对暖海高空多血条风暴阶段 | Boss 重生器 / 新卫城 | 同上 |
| **诡厄巫法** | 大臣（Minister，精英事件） | ★★ | 附魔钻套；灵魂能量 ≥ 7500 高不祥之兆袭击概率登场 | 再次触发高阶袭击 | 持有不祥之球（`goety` 精确 ID 实装核准） |
| **诡厄巫法** | 维齐尔（Vizier） | ★★ | 附魔钻套 + 盾；林地府邸读黑暗卷轴召唤 | 新林地府邸/复召卷轴 | 持有灵魂红宝石（实装核准 ID） |
| **诡厄巫法** | 使徒（Apostle） | ★★★ | 合金套 + 抗火 + 远近结合；**务必在下界开安息日仪式** | 暗黑祭坛反复安息日仪式 | 持有邪秽之血（实装核准 ID） |
| **诡厄巫法** | 红石巨兽（Redstone Monstrosity） | ★★★★ | 顶配高防 + 团队集火；末地城终焉卷轴 + 模具构筑唤醒 | 重新构筑模具 + 灵魂能量 | 持有专属战利品 / 击杀进度（实装核准 ID） |
| **诡厄巫法** | 末影守望者（Ender Keeper） | ★★★★ | 顶配机动 + 抗吸血续航；末地终焉终端虚空神殿激活 | 虚空神殿材料复召 | 持有专属掉落（实装核准 ID） |

> **工程严格约束**：新增《灾变》与《诡厄巫法》的全部物品/实体/进度 ID 严禁凭记忆手填；v0.5.0 隔离服冷启动后，必须沿用本仓已验证的 `tools/extract_catalog.py` 导出注册表快照（【仓库实证】`docs/wintertown/v04-gate.md`），再由脚本校验写入 `b00.snbt`。

---

### 接口 B：YUNG's 地牢 + Boss 战利品表 / 战利品箱 / `Lootr` 联动接口

1. **结构与战利品四级分层标准**：
   - **T1 地表与浅层箱（★）**：YUNG's 废弃矿井 / 常规地牢 / 沙漠神殿 / 丛林神庙 / 女巫小屋 / Extras 微遗迹 / 暮色娜迦巫妖外围箱 → 注入基础铜/银 `Numismatics` 货币、初阶匠魂模具模板、农夫基础种子/香料、初阶 Relics 经验源。
   - **T2 深入与异界箱（★★）**：YUNG's 海底神殿 / 下界要塞 / 要塞 / 深暗墓穴 / 永恒星光锻造厂 / 天境青铜白银 / 暮色三路箱 → 注入中阶货币、匠魂强化槽材料、诡厄暗黑仪式基础触媒、海洋/下界稀有料理食材、寻路辅助材料。
   - **T3 高危与奇观箱（★★★）**：YUNG's 末地主岛 / 永恒星光诅咒花园 / 天境黄金 / 灾变前中段结构箱 / 暮色最终城堡 → 注入高阶货币、跨维匠魂合金熔炼核心、诡厄高阶聚晶材料、战前盛宴材料、高阶饰品升级源。
   - **T4 终局 Boss 专属箱/掉落（★★★★）**：灾变终局四天王 / 诡厄终局双 Boss / 暮色圆梦「暮色王座纪念宝箱」 → 注入荣誉陈列品、终局锻造核心、大额纪念币、跨系统顶级配方催化剂（**绝不直接塞入破坏数值的非原属毕业神器**）。
2. **统一数据包命名与加载约定（纯数据驱动，零代码冲突）**：
   - 新增独立数据包目录 `v05/wintertown_adventure/`，由 **`Paxi`** 挂载至 `config/paxi/datapacks/wintertown_adventure/`（彻底解决单人新档需手工启用数据包的痛点）；
   - **数据包路径约定**：
     - 分层注入表：`data/wintertown_adventure/loot_tables/inject/tier_1_overworld.json` ～ `tier_4_endgame.json`；
     - 暮色圆梦纪念箱：`data/wintertown_adventure/loot_tables/chests/twilight_crown_reward.json`；
     - Boss 跨系统补充表：通过 Forge 原生 Global Loot Modifiers（或标准战利品表覆写+引用原表）按 `loot_table_id` 精准附加，不粗暴覆盖原模组掉落，避免破坏原模组钥匙/奖杯必掉逻辑；
     - **零冲突校验**：所有战利品表引用的物品 ID 必须通过 `tools/extract_catalog.py` 注册表白名单校验（杜绝 `Cultural Delights` 类未知物品报错）。
3. **`Lootr` 联机分配与保底规范**：
   - 继续沿用 `server/config/lootr-common.toml` 既定基线：`convert_wooden_chests = true`、`convert_trapped_chests = true`、`convert_mineshafts = true`、`convert_elytras = true`、`randomise_seed = true`、`blast_resistant = true`（【仓库实证】）；
   - **严禁开启 `decay_all` 或 `refresh_all`**（防止刷子挂机无限白嫖地牢箱击穿经济）；
   - 若实测发现 Cataclysm 或 Goety 存在自定义非木质宝箱方块未自动转化，登记进 `lootr-common.toml` 的 `additional_chests = [...]` 白名单（**【待客户端实测】**）；
   - 保底机制：每个 T2+ Boss 战利品箱必须包含 **1 条固定必出池（`rolls: 1`，给核心反哺素材或纪念币）+ 1 条随机惊喜池（权重抽取饰品/食材/模具）**，保证“绝不开空手”。

---

### 接口 C：冒险 → 六大生活/制造/经济系统跨系统反哺映射表

| 目标系统 | 从冒险/地牢/Boss 获得的专属反哺输入 | 反哺落地载体（零冲突数据驱动） | 反哺回流到冒险的价值 |
|---|---|---|---|
| **1. 匠魂锻造**（`Tinkers' Construct 3.11` + `Things` + `Delight`） | ① 异界/Boss 金属核心（深暗遗忆金属、星光傀儡钢、灾变合金碎片、暮色炽铁）；② 地牢掉落基础模具与强化槽材料 | 纯 JSON 数据包（沿用 `v04/wintertown_create` 零代码模式，不装高危 `TCIntegrations`）：新增焦黑熔炉熔炼配方与平衡属性材料定义 | 造出高耐久/不毁/破甲武器与 3×3 工程开路工具，直接提升高阶 Boss 攻略手感 |
| **2. 诡厄巫法**（`Goety`） | ① 全线冒险刷怪高效产出海量灵魂能量；② YUNG's/异界地牢箱产出黑书仪式稀有触媒与暗黑卷轴线索；③ v0.5.1 `Goety: Cataclysm` 接入灾变仆从材料 | `goety-*.toml` 配置 + `wintertown_adventure` 战利品表注入 | 法师群体辅助、召唤构装体扛伤与功能性法术，丰富 3～5 人团战职业分工 |
| **3. Relics & Artifacts 饰品**（含 `RAR-Compat` + `Majrusz's`） | ① YUNG's 全家桶 + `Lootr` 大幅拓展饰品产出点；② 高阶 Boss 与地牢箱提供饰品升星所需大量经验与专属词条重塑资源 | 保持 `v04/wintertown_create` 已锁定的 7 类 Curios 槽位上限（防堆满超模）+ 分层战利品池权重微调 | 形成真正有取舍的“泰拉瑞亚式配装”，针对不同 Boss 换装（抗火/深海/机动/吸血） |
| **4. 机械动力工业**（`Create 6.0.8` 全家桶） | ① YUNG's 矿井/地牢与深暗/灾变工厂产出稀有矿石与工业组件；② 冒险海量经验直供 `Create: Enchantment Industry` 液态经验附魔工厂 | 沿用 `v04/wintertown_create` 粉碎矿熔炼思路 + 战利品表补充稀有工业原料 | 工业党批量产弹药、自动附魔顶级装备、修火车直达外圈奇观前哨站 |
| **5. 农夫乐事与烹饪**（`Farmer's` + `Brewin'` + `Ocean's` + `My Nether's`） | ① 异界与深海/下界地牢产出稀有食材、调味料、陈酿配方材料（九头蛇肉排、下界/海洋珍味、异界浆果） | 战利品表注入稀有食材；保持 `Ecliptic Seasons` 温和四季全年不枯萎基线 | 大厨党烹制高饱和+舒适回血+酿酒增益的战前盛宴，成为 ★★★~★★★★ 开荒刚需 |
| **6. Numismatics 货币经济**（`Create: Numismatics 1.1.0` + `Trading Floor`） | ① T1~T4 地牢箱与 `B00` 里程碑产出分档硬币（Spur/Bevel/Sprocket/Cog/Crown 等原生面额）；② 冒险党回镇采购补给把货币花给农夫/工匠/建筑党 | FTB `B00` 白名单奖励 + 镇口 `Numismatics` 售货机/银行终端 + 严禁无限刷钱回收口 | 打通全服交易循环：冒险党靠打怪赚钱买大餐与建材，生活党靠卖货赚钱买稀缺探险战利品 |

---

### 接口 D：FTB Quests `B00` Boss 总览连线拓扑 + 里程碑奖励白名单规范

#### 1. 规则边界演进（从 v0.4.0 到 v0.5.0 的精确变更）

| 章节分类 | 涉及章节 | 依赖连线规则 | 奖励规则 |
|---|---|---|---|
| **探索引导与生活章（零奖励红线区）** | `g00`、`a01`~`a06`、`l01`~`l05` | **保持禁止 `dependencies`**（完全自由阅读与跳章） | **严格保持零奖励**（`rewards` 禁止出现），杜绝流水线打卡薅羊毛 |
| **首领总览专页（白名单奖励区）** | **`b00`** | **仅列内纵向连线**（6 列+暮色终章互不跨列锁定，保持有向无环图 DAG） | **开放受控白名单奖励**：每击败 1 位 Boss 可手动领取一次个人奖（`team_reward: false`），限「探索减负物 + 分阶 `Numismatics` 货币 + 纪念装饰」，禁止 `can_repeat` 与毕业装备 |
| **图鉴收集里程碑（白名单奖励区）** | `c01`、`c02`（仅限 25%/50%/75%/100% 阶梯总里程碑节点） | 保持无硬前置依赖 | 仅顶层百分比里程碑节点开放「荣誉徽章 + 适量货币」，单件收集节点保持零奖励 |

- **CI 门禁代码接口预留（交接给工程侧升级 `tools/alpha.py` & `tools/test_pack.py`）**：
  - 原硬编码 `require("rewards" not in q ...)` 升级为 **白名单校验器**：
    1. 仅允许章节在 `REWARD_ALLOWED_CHAPTERS = {"b00", "c01", "c02"}` 且任务 ID 登记在 `tools/reward_whitelist.json` 的节点声明 `"rewards"`；
    2. 自动断言所有奖励均为单次手动个人奖（禁止 `auto_claim: true`、禁止 `can_repeat: true`）；
    3. 自动断言奖励物品 ID 必须属于允许类别白名单（货币/寻路/传送卷轴/消耗补给/模具/装饰），并校验堆叠数量上限不超过该阶位配额；
    4. 100% 保留原有 149 个历史冻结 ID 及其归属，绝不破坏旧档进度映射。

#### 2. `B00` 六大冒险线拓扑槽位预留（规划 ID 号段，暂不填逐字文案）

- **ID 号段规划**：
  - 既有四列保留原 ID（`3000000000000001`～`3000000000000012`，【仓库实证】`b00.snbt`）；
  - 暮色结局圆梦终章节点：预留 `3000000000000013`（挂接在九头蛇/暮初恶魂/冰雪女王三路之后，设 `dependency_requirement: "all_completed"`）；
  - 末地主岛重制节点：预留 `3000000000000014`（可选独立锚点）；
  - 列 5 · 《灾变》（8 位 Boss）：预留 `3000000000000020`～`300000000000002F`（建议 x 坐标 `8.5` 与 `10.5` 双子列：前中段 4 位 → 终局四天王 4 位）；
  - 列 6 · 《诡厄巫法》（大臣 + 4 主 Boss）：预留 `3000000000000030`～`300000000000003F`（建议 x 坐标 `13.0`：大臣/维齐尔 → 使徒 → 红石巨兽/末影守望者）；
  - 对应新增详述引导章槽位：`a05`（灾变探索指南，ID 段 `105...`）、`a06`（诡厄巫法指南，ID 段 `106...`），并同步更新 `g00` 首页 `quest_links` 与 `WinterTown-Quests-Art` 背景图。

```mermaid
flowchart TD
    TOP["B00 诸界首领讨伐录 · 六列自由并行总览"]

    subgraph C1["列1 · 永恒星光"]
        E1["守门人 ★"] --> E2["星光傀儡 ★★"]
        E1 --> E4["永冻 ★★"]
        E2 --> E3["月藤巨物 ★★★"]
    end

    subgraph C2["列2 · 天境"]
        A1["滑行魔石 ★"] --> A2["武神女王 ★★"]
        A2 --> A3["烈阳巨灵 ★★★"]
    end

    subgraph C3["列3 · 深暗之园"]
        U1["开启深暗之园"] --> U2["遗忆守卫 ★★"]
    end

    subgraph C4["列4 · 暮色森林 + 圆梦结局"]
        T1["娜迦 ★"] --> T2["巫妖 ★"]
        T2 --> T3["米诺菇→九头蛇 ★★"]
        T2 --> T4["幻影骑士→暮初恶魂 ★★"]
        T2 --> T5["雪怪首领→冰雪女王 ★★★"]
        T3 --> T6["最终城堡圆梦终战 ★★★"]
        T4 --> T6
        T5 --> T6
    end

    subgraph C5["列5 · 灾变 新增"]
        CA1["末影守卫 / 合金巨兽 / 遗魂 / 先驱者 ★★★"] --> CA2["烈焰魔 / 利维坦 / 咒翼灵骸 / 斯库拉 ★★★★"]
    end

    subgraph C6["列6 · 诡厄巫法 新增"]
        GO1["大臣 / 维齐尔 ★★"] --> GO2["使徒 ★★★"]
        GO2 --> GO3["红石巨兽 / 末影守望者 ★★★★"]
    end

    TOP -. 视觉索引不锁前置 .-> E1
    TOP -. 视觉索引不锁前置 .-> A1
    TOP -. 视觉索引不锁前置 .-> U1
    TOP -. 视觉索引不锁前置 .-> T1
    TOP -. 视觉索引不锁前置 .-> CA1
    TOP -. 视觉索引不锁前置 .-> GO1
```

---

### 接口 E：未来新增冒险模组标准化接入清单 + 分期落地路线

#### 1. 未来新增冒险模组 8 步标准接入清单（例如后续 `Mowzie's Mobs` / `Bosses of Mass Destruction`）

任何新冒险模组想进入 WinterTown，必须按以下 8 步走完准入流程，缺一不可：
1. **锁表与许可准入**：查清 1.20.1 Forge 47.4.32 精确版本、SHA-512、双端归属、前置库及分发许可（严禁 ARR 文件混入 Modrinth `.mrpack` 镜像，沿用 `v04/versions.lock.json` 规范）；
2. **维度与性能预算评估**：核实是否新增维度（建议全服异界维度总数严控 ≤ 6 个，优先引入主世界/下界/末地非增维模组如 `Mowzie's Mobs`），记录隔离服冷启动时间与 4 核 8G 下空载/跑图 MSPT；
3. **注册表快照提取**：隔离服冷启动后执行 `tools/extract_catalog.py` 导出全部实体、物品、战利品表与简中缺失项；
4. **阶位落点（接入接口 A）**：将该模组每个 Boss 填入 ★～★★★★ 四阶表，核验多人重复挑战方式与地形破坏开关；
5. **战利品与 `Lootr` 联动（接入接口 B）**：确认结构箱子是否被 `Lootr` 自动转换（异常则加 `additional_chests`），将其结构接入 T1~T4 战利品分层池；
6. **跨系统反哺挂钩（接入接口 C）**：至少打通 2 条生活/制造系统反哺（例如特殊材料入匠魂、掉落入诡厄/食材/货币商店）；
7. **任务书与美术集成（接入接口 D）**：在 `B00` 追加独立列或纳入主世界奇观列、更新 `c01`/`c02` 图鉴与 `WinterTown-ZH` 简中翻译、登记 `reward_whitelist.json` 并跑通 `test_pack.py` + `test_v04.py` 回归；
8. **隔离副本实机通关验收**：完成单人 + 2 人错峰开箱、参战归属、复战与停服重启全流程复核后方可合并主线。

#### 2. 分期落地路线与团队工单交接边界

| 阶段版本 | 定位与交付范围 | 给工程团队（Sol / Codex）的工单边界 | 给文案与体验策划的工单边界 |
|---|---|---|---|
| **v0.5.0（核心冒险成型版）** | ① 锁定新增模组：`YUNG's Better End Island`、`YUNG's Extras`、`Paxi`、`L_Ender's Cataclysm` + `Lionfish API`、`Goety` + `Patchouli`（及按决策 1 实测 `Twilight Endgame`）；② 落地 `goety-*.toml` / `cataclysm-*.toml` 防拆家与仆从上限受管配置；③ 落地 `wintertown_adventure` 战利品注入包 + 暮色圆梦数据包（保底必做）；④ 升级 `tools/alpha.py` 支持 `B00` 奖励白名单校验 + `extract_catalog.py` 导出新注册表 | 负责增量锁表 `v05/versions.lock.json`、双端校验脚本、隔离服冷启动与 MSPT 压测、数据包 JSON 编写、`Lootr` 白名单核验、CI 回归全绿；**不擅自编造任务剧情文案** | 在工程导出精确注册表 ID 后，负责撰写 `a05`（灾变）、`a06`（诡厄）、`b00` 新增节点与暮色圆梦章节的简洁直白中文文案（严格延续 PR #19 去模板化风格），并敲定白名单奖励具体物品与金币数值 |
| **v0.5.1（跨线深化与手感打磨版）** | ① 视 v0.5.0 负载实测接入 **`Goety: Cataclysm`** 跨线联动；② 可选接入不增维度的 **`Mowzie's Mobs`**（+ `GeckoLib`）；③ 补齐 `WinterTown-ZH` 全部新模组简中翻译与 `WinterTown-Quests-Art` 新增章节雪景底图；④ 按实测反馈微调货币商店价格与 Boss 伤害倍率 | 负责增量锁表、简中占位符自动校验脚本、新结构地形贴合复测、多人错峰实测日志归档 | 负责 `Goety: Cataclysm` / `Mowzie's Mobs` 联动指引、全图鉴 `c01`/`c02` 增量条目校对与玩家常见问题手册更新 |
| **v0.6.0（远期观察池）** | 视长期档玩家推进深度决定是否开启超终局（如 `Goety: Revelation`、或重档备选 `Aether Reforged`）与资源维度周期重置自动化 | 保持旧档绝对安全备份还原演练，不破坏永久主世界 | 根据玩家真实联机反馈迭代高阶活动与小镇公共地标挑战 |

---

## 6. 风险清单与【待客户端实测】验收核对表

遵循本仓零隐瞒原则，以下所有涉及运行时交互、渲染、地形生成与多人联机的关键点均明确标注为 **【待客户端实测】**，在 v0.5.0 隔离服与实机客户端全部通过前，**严禁直接覆盖长期正式档**：

| 序号 | 风险点 / 待实测项 | 潜在影响 | 验收标准与回退手段 |
|---|---|---|---|
| 1 | **【待客户端实测】Cataclysm 大型奇观与 `Terralith 2.5.4 + Tectonic 3.0.17` 地形融合** | 沉没之城、卫城、诅咒金字塔等巨型建筑可能出现边缘削切或半空悬浮 | 在隔离新档用 `/locate structure` 抽检 8 座主结构外观；若某结构地形严重畸变，在配置调整生成间距/白名单群系 |
| 2 | **【待客户端实测】`Lootr 0.7.35.94` 对 Cataclysm / Goety / YUNG's Better End Island 容器的转换率** | 若特殊容器未转为 Lootr 箱，会导致多人先到先得、晚到空箱 | 双账号依次开同一地牢所有箱子，确认每人独立掉落且无未解析战利品表告警；漏转方块加入 `additional_chests` |
| 3 | **【待客户端实测】`Goety` 防拆家、仆从上限与 `Ready Player Fun` 空服暂停协同** | 使徒/红石巨兽破坏建筑、大量仆从拖垮 MSPT、空服暂停恢复后仪式/事件计时异常 | 实测 `goety-*.toml` 炸地形关闭生效；测试 3 人同时带满仆从 10 秒中位 MSPT；复测全员下线 15 秒暂停再重连 |
| 4 | **【待客户端实测】`Twilight Endgame` 与 `Twilight Forest 4.3.2508` 兼容性及多人复战** | 同人 `1.0.0` 初版可能存在城堡刷怪异常、版本接口变动或单次击杀后无法重打 | 隔离服实测登顶触发、击杀掉落与第二名玩家复战；若任一项不绿，立即按决策 1 切换至 **WinterTown 自研数据包圆梦保底方案** |
| 5 | **【待客户端实测】`Patchouli` 接入对 `v04/wintertown_create` 已有配方过滤规则的影响** | `v04-gate.md` 中曾过滤 `buildinggadgets2` 缺失 Patchouli 的手册配方，装上 Patchouli 后需复核是否释放该手册及有无新冲突 | 隔离服重启核验日志零 Recipe Error，客户端打开《黑书》与 Building Gadgets 手册排版正常 |
| 6 | **【待客户端实测】`Embeddium 0.3.31` 客户端渲染与内存余量（16 GB 物理机基线）** | 新增 Cataclysm + Goety 复杂 Boss 粒子/模型后，客户端 `-Xmx 8G` 内存占用与帧率需守住底线 | 在 16 GB / 4060 基线机实测进服、打开 `B00` 6 列任务页与雪景背景、Boss 战特效帧率及 `spark` 服务端堆内存 |
| 7 | **【待客户端实测】FTB Quests `B00` 白名单手动领奖与错峰队友补领防刷** | 验证 `default_reward_team: false` + 个人 UUID 领奖键下，A 与 B 是否各领一次、退队重进是否无法重复领奖 | 双账号按 `docs/wintertown/guide/FTB.md` 错峰与建队/离队矩阵逐项实测 |

---

## 附录：权威查证来源索引

- **仓库实证依据**：`DESIGN.md`、`MODS.md`、`CHANGES.md`、`versions.lock.json`、`alpha/versions.lock.json`、`v04/versions.lock.json`、`docs/wintertown/v0.4-expansion-plan.md`、`docs/wintertown/v04-gate.md`、`docs/wintertown/guide/CHAPTERS.md`、`docs/wintertown/guide/FTB.md`、`docs/wintertown/adventure/A04.md`、`alpha/config/ftbquests/quests/data.snbt`、`alpha/config/ftbquests/quests/chapter_groups.snbt`、`alpha/config/ftbquests/quests/chapters/b00.snbt`、`server/config/lootr-common.toml`、`v04/wintertown_create/pack.mcmeta`、`v04/wintertown_create/data/relics/curios/entities/modifier.json`、`tools/alpha.py`、`tools/test_pack.py`、`tools/test_v04.py`。
- **外部模组与标杆包查证来源**：
  - YUNG's 家族：[YUNG's Better End Island (Modrinth)](https://modrinth.com/mod/yungs-better-end-island/version/1.20-Forge-2.0.6) · [YUNG's Extras (Modrinth)](https://modrinth.com/mod/yungs-extras/version/1.20-Forge-4.0.3) · [Paxi (Modrinth)](https://modrinth.com/mod/paxi/version/1.20-Forge-4.0) · [YUNG's Cave Biomes (Modrinth)](https://modrinth.com/mod/yungs-cave-biomes/version/1.20.1-Forge-2.0.5) · [YUNG's Better Caves (CurseForge)](https://www.curseforge.com/minecraft/mc-mods/yungs-better-caves) · [YUNG's Better Portals (CurseForge)](https://www.curseforge.com/minecraft/mc-mods/yungs-better-portals)
  - 《灾变》：[L_Ender's Cataclysm (CurseForge)](https://www.curseforge.com/minecraft/mc-mods/lendercataclysm) · [Lionfish API (CurseForge)](https://www.curseforge.com/minecraft/mc-mods/lionfish-api)
  - 《诡厄巫法》：[Goety - The Dark Arts (Modrinth)](https://modrinth.com/mod/goety) · [Goety (CurseForge)](https://www.curseforge.com/minecraft/mc-mods/goety) · Goety: Cataclysm / Goety: Revelation（CurseForge & Modrinth 1.20.1 Forge）
  - 暮色森林结局同人 DLC：[Twilight Endgame (Modrinth)](https://modrinth.com/mod/twilight-endgame) · [Twilight Forest Final Boss (CurseForge)](https://www.curseforge.com/minecraft/mc-mods/twilight-forest-final-boss) · 暮色森林：终焉（`docs/wintertown/adventure/A04.md` 既有 MCMOD `26985` 记录）
  - 标杆冒险整合包公开机制资料：Prominence II (Hasturian Era)、Integrated MC、All the Mods 9 (ATM9)、DawnCraft、Cisco's Fantasy Medieval RPG（CurseForge / 官方 Wiki / 社区公开文档）。
