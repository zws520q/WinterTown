# 冬日小镇 · 0.2.0 模组表

## 0.6.0 可选居民与好友互动

按[试住指南](residents/README.md)从干净的 0.6.0 生成试装副本，客户端 125 个 JAR，专服 116 个。常规 0.6.0 构建保持原样。两端各替换两个 FTB 文件，增加六个模组。第三方文件见[居民锁表](residents/versions.lock.json)、[好友互动锁表](residents/friends.lock.json)和[订单锁表](residents/orders.lock.json)。

| 模组与作者发布页 | 用途和前置 |
|---|---|
| [WH: NPCs 1.0.3](https://modrinth.com/mod/without-honor-npcs/version/z6IB3dQA) | 居民实体、对话、日程和阵营。Forge ≥ 47.3.19，装有 FTB Quests 时要求 ≥ 2001.2.1。 |
| [往来 1.2.3](https://modrinth.com/mod/contact-loverekindled/version/bGdlDxEX) | 邮筒、信件和包裹。需要 OELib ≥ 0.1.3。 |
| [OELib 0.3.2](https://www.curseforge.com/minecraft/mc-mods/oelib/files/9486539) | 往来和 ContactQuests 共用。已有好友试装的副本不再加载 0.2.4.1。 |
| [Hardcore Revival 20.1.19](https://modrinth.com/mod/hardcore-revival/version/7WqVfW0w) | 倒地救援。需要 Balm ≥ 7.3.32，复用原包的 7.3.44。 |
| [FTB Quests 2001.4.22](https://www.curseforge.com/minecraft/mc-mods/ftb-quests-forge/files/8078538) | 替换 2001.4.18。保留原任务和团队记录。 |
| [FTB Library 2001.2.13](https://www.curseforge.com/minecraft/mc-mods/ftb-library-forge/files/8226927) | 替换 2001.2.9。 |
| [ContactQuests 2.4.0](https://modrinth.com/mod/contactquests/version/7hdCiqtB) | 居民收件、组队交货和退件。复用 FTB Teams 2001.3.2 和 Kotlin for Forge 4.13.0。 |
| [WinterTown Orders 0.5.0](residents/bridge/src/town/winter/orders/TownEvents.java) | 随试装工具本地编译，复用 Create 6.0.8 和[来客簿](residents/VISITORS.md)。七位特殊居民各有团队主线和[个人日常](residents/bridge/src/town/winter/orders/DailyOrders.java)。薇薇安另有个人剧情、送礼和亲笔回信。从 0.4.0 升级时，双端更新扩展、新增「小镇来信 · 明天的邮戳」章节并合入收件人。 |

保留 Supplementaries 的礼物盒和 Cluttered 的两种纸张装饰。信封改为上下两排纸，救援动作改为 7 秒。详见[组队订单与个人好感](residents/CONTACTQUESTS.md)。

## 0.4.0 隔离验证

在下列两层锁上叠加 [36 个精确文件](v04/versions.lock.json)，共 95 个，客户端 92、服务端 88。每项列出来源、许可、文件大小、SHA-512、安装侧、项目依赖与 Forge 必需依赖范围。仅限本机，服务端冷启动通过，客户端渲染与多人待验。见[范围、排除项及复现](docs/wintertown/v04-gate.md)。

## 0.3.0-alpha 本机附加项

在以下基线之外增加四个双端文件，共 59 个模组，客户端 56 个，服务端 53 个。仅在独立实例中安装。精确大小和 SHA-512 见[附加锁](alpha/versions.lock.json)。[本机准备与回退](docs/ALPHA.md)。

| 文件 | 许可 | 前置与范围 |
|---|---|---|
| [FTB Library 2001.2.9](https://www.curseforge.com/minecraft/mc-mods/ftb-library-forge/files/6164053) | ARR | 复用 Architectury 9.2.14 |
| [FTB Teams 2001.3.2](https://www.curseforge.com/minecraft/mc-mods/ftb-teams-forge/files/7499810) | ARR | Library、Architectury，默认保留个人队伍 |
| [FTB Quests 2001.4.18](https://www.curseforge.com/minecraft/mc-mods/ftb-quests-forge/files/7608804) | ARR | Teams、Library、Architectury，未启用额外过滤器和奖励 |
| [永恒星光 Forge 回移版 0.9.2](https://www.curseforge.com/minecraft/mc-mods/eternal-starlight-forge/files/10389538) | MIT | Forge 47+，新增星光维度及主世界遗迹，限新测试档 |

按 [FTB 分发许可](https://feed-the-beast.com/raw/docs/mod-license)，保留原有 Modrinth 基线，FTB 文件只在本地独立取得。不上传附加 JAR，不对外提供已组装的副本。

## 0.2 基线

点击各模组可查看精确版本的发布页。语言列仅检查主文件中有无简体中文语言文件，不能代表翻译完整度；补充汉化见 [WinterTown-ZH](client/resourcepacks/WinterTown-ZH/)。

|模组|版本|安装位置|简中资源|
|---|---|---|---|
|[Create](https://modrinth.com/mod/create/version/8amzvn9x)|mc1.20.1-6.0.8|双端|有|
|[Farmer's Delight](https://modrinth.com/mod/farmers-delight/version/SiIpcZzM)|1.20.1-1.3.4|双端|有|
|[Lootr](https://modrinth.com/mod/lootr/version/mWTXC1ZX)|0.7.35.94|双端|有|
|[Waystones](https://modrinth.com/mod/waystones/version/Y0IgdaoP)|14.1.21+forge-1.20.1|双端|有|
|[Balm](https://modrinth.com/mod/balm/version/dDN38ae7)|7.3.44+forge-1.20.1|双端|未检出|
|[Carry On](https://modrinth.com/mod/carry-on/version/ZB4PFIjQ)|2.1.6|双端|有|
|[Artifacts](https://modrinth.com/mod/artifacts/version/wvGxoBog)|9.5.20|双端|有|
|[Curios API](https://modrinth.com/mod/curios/version/IPQlZkz1)|5.14.1+1.20.1|双端|有|
|[Cloth Config API](https://modrinth.com/mod/cloth-config/version/XDxq18VI)|11.1.165+forge|双端|有|
|[Sophisticated Backpacks](https://modrinth.com/mod/sophisticated-backpacks/version/WVSWWqHW)|1.20.1-3.26.27.2293|双端|有|
|[Sophisticated Core](https://modrinth.com/mod/sophisticated-core/version/IW9FvZxV)|1.20.1-1.5.50.2543|双端|有|
|[Storage Drawers](https://modrinth.com/mod/storagedrawers/version/53npfO5m)|1.20.1-12.15.1|双端|有|
|[Handcrafted](https://modrinth.com/mod/handcrafted/version/N7wZwOFy)|3.0.6|双端|有|
|[Resourceful Lib](https://modrinth.com/mod/resourceful-lib/version/OhsHaCcW)|2.1.29|双端|未检出|
|[Comforts](https://modrinth.com/mod/comforts/version/gBDsc134)|6.4.0+1.20.1|双端|有|
|[AppleSkin](https://modrinth.com/mod/appleskin/version/XdXDExVF)|2.5.1+mc1.20.1|双端|未检出|
|[Create: Steam 'n' Rails](https://modrinth.com/mod/create-steam-n-rails/version/sWuWpSM1)|1.7.4+forge-mc1.20.1|双端|有|
|[FerriteCore](https://modrinth.com/mod/ferrite-core/version/DG5Fn9Sz)|6.0.1|双端|未检出|
|[ModernFix](https://modrinth.com/mod/modernfix/version/3tOhOJc4)|5.29.1+mc1.20.1|双端|有|
|[Jade 🔍](https://modrinth.com/mod/jade/version/Fsg63VLw)|11.13.4+forge|双端|有|
|[Architectury API](https://modrinth.com/mod/architectury-api/version/1MKTLiiG)|9.2.14+forge|双端|未检出|
|[Create Crafts & Additions](https://modrinth.com/mod/createaddition/version/9LgyB6Yb)|forge-1.20.1-1.3.3|双端|有|
|[The Aether](https://modrinth.com/mod/aether/version/2411kUqF)|1.20.1-1.5.2-neoforge|双端|有|
|[YUNG's API](https://modrinth.com/mod/yungs-api/version/PJOYAmAs)|1.20-Forge-4.0.6|双端|未检出|
|[YUNG's Better Mineshafts](https://modrinth.com/mod/yungs-better-mineshafts/version/kVO57zxB)|1.20-Forge-4.0.4|双端|未检出|
|[YUNG's Better Dungeons](https://modrinth.com/mod/yungs-better-dungeons/version/kPiQ6v4q)|1.20-Forge-4.0.4|双端|有|
|[YUNG's Better Strongholds](https://modrinth.com/mod/yungs-better-strongholds/version/rwiShgsc)|1.20-Forge-4.0.3|双端|未检出|
|[Clumps](https://modrinth.com/mod/clumps/version/nAHGB5ls)|12.0.0.4|双端|未检出|
|[Just Enough Items (JEI)](https://modrinth.com/mod/jei/version/9jqubC9n)|15.56.0.205|双端|有|
|[Embeddium](https://modrinth.com/mod/embeddium/version/UTbfe5d1)|0.3.31+mc1.20.1|客户端|有|
|[Entity Culling](https://modrinth.com/mod/entityculling/version/cpYS7AdN)|1.12.3|客户端|有|
|[Mouse Tweaks](https://modrinth.com/mod/mouse-tweaks/version/7JVXOe3K)|1.20.1-2.25.1-forge|客户端|未检出|
|[Xaero's Minimap](https://modrinth.com/mod/xaeros-minimap/version/dB6E0CY9)|forge-1.20.1-26.6.0|客户端|有|
|[Xaero's World Map](https://modrinth.com/mod/xaeros-world-map/version/KtEupJvB)|forge-1.20.1-1.47.0|客户端|未检出|
|[Better Advancements](https://modrinth.com/mod/better-advancements/version/zKOCnRdK)|0.6.0.73|客户端|未检出|
|[spark](https://modrinth.com/mod/spark/version/4FXHDE9F)|1.10.53-forge|服务端|未检出|
|[Chunky](https://modrinth.com/mod/chunky/version/4FTDk9wv)|1.3.146|服务端|未检出|
|[Ready Player Fun](https://modrinth.com/mod/ready-player-fun/version/t4YcNELq)|1.20.1-3.0.1.2-FORGE|服务端|未检出|
|[Terralith](https://modrinth.com/mod/terralith/version/WeYhEb5d)|2.5.4|双端|未检出|
|[Tectonic](https://modrinth.com/mod/tectonic/version/KLmvRxwh)|3.0.17|双端|未检出|
|[Lithostitched](https://modrinth.com/mod/lithostitched/version/Uqt1Zm1l)|1.4.12-forge-20.1|双端|未检出|
|[Ecliptic Seasons](https://modrinth.com/mod/ecliptic-seasons/version/TfrLk7Hn)|0.15.6.2|双端|有|
|[The Undergarden](https://modrinth.com/mod/the-undergarden/version/pXfmvzA9)|0.8.14|双端|有|
|[Structory](https://modrinth.com/mod/structory/version/FkaSuQb0)|1.3.5|双端|有|
|[YUNG's Better Ocean Monuments](https://modrinth.com/mod/yungs-better-ocean-monuments/version/SN4iZ7wf)|1.20-Forge-3.0.4|双端|未检出|
|[YUNG's Better Desert Temples](https://modrinth.com/mod/yungs-better-desert-temples/version/lRK2ZA9U)|1.20-Forge-3.0.3|双端|未检出|
|[YUNG's Better Jungle Temples](https://modrinth.com/mod/yungs-better-jungle-temples/version/CXQc6EnZ)|1.20-Forge-2.0.5|双端|未检出|
|[YUNG's Better Witch Huts](https://modrinth.com/mod/yungs-better-witch-huts/version/mwlYB7rq)|1.20-Forge-3.0.3|双端|未检出|
|[YUNG's Better Nether Fortresses](https://modrinth.com/mod/yungs-better-nether-fortresses/version/2nUEz0zq)|1.20-Forge-2.0.6|双端|未检出|
|[YUNG's Bridges](https://modrinth.com/mod/yungs-bridges/version/KgO1gfM2)|1.20-Forge-4.0.3|双端|未检出|
|[Nature's Compass](https://modrinth.com/mod/natures-compass/version/eRSDvCjN)|1.20.1-1.12.0-forge|双端|有|
|[Explorer's Compass](https://modrinth.com/mod/explorers-compass/version/7ZdJbCOx)|1.20.1-1.4.0-forge|双端|有|
|[Noisium](https://modrinth.com/mod/noisium/version/gbYUKrDP)|2.3.0+mc1.20-1.20.1|双端|未检出|
|[Radium](https://modrinth.com/mod/radium/version/n947JjJH)|0.12.4|双端|未检出|
|[Alternate Current](https://modrinth.com/mod/alternate-current/version/kC6SY4Zp)|forge-mc1.20-1.7.0|双端|未检出|

## 0.5.0 冒险增量

独立本地叠加层使用 [精确版本、发行链接、许可和散列](v05/versions.lock.json)。双端新增末地主岛 2.0.6、Extras 4.0.3、Paxi 4.0、灾变 3.31、Lionfish API 3.0、诡厄 2.5.62.2 和 Patchouli 85，复用 YUNG’s API 4.0.6 与 Curios 5.14.1。客户端另装 Loot Beams Refork 3.4.7、Nirvana Lib 2.2.0、Common Networking 1.0.6 和 Enhanced Boss Bars 1.1.3，配套血条资源包 1.6 单计。共 106 个独立 JAR，客户端 103，服务端 95。

Twilight Endgame 1.0.0 专用服试启缺 GeckoLib，已剔除。暮色王冠使用现有实体和 Lootr。仅在隔离新档使用，移除会丢失新增注册内容和进度，回退用升级前备份。详见[隔离验收与缺测](docs/wintertown/v05-gate.md)。
