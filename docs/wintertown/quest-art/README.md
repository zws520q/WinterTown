# WinterTown 0.5.0 任务书背景与首领演出

[18 章片段](images.json) · [验证记录](CHECKS.md) · [插画来源](../../../client/resourcepacks/WinterTown-Quests-Art/CREDITS.md) · [字形与音效来源](../../../client/resourcepacks/WinterTown-Boss-FX/CREDITS.md)

目标环境为 Minecraft Java 1.20.1、Forge 47.4.32、FTB Quests 2001.4.18 和 FTB Library 2001.2.9。保留 0.4 的 13 张原图和索引，按[冒险规划](../adventure-system-blueprint-v2.md)与[生活规划](../life-and-create-blueprint.md)新增五张。章节索引不分配游戏 ID。新增条目是待挂接的资源，未写入任务定义。

## 首领演出

单独启用 [WinterTown-Boss-FX](../../../client/resourcepacks/WinterTown-Boss-FX/)，文件夹模式选项值为 `file/WinterTown-Boss-FX`。字体使用 `wintertown:fx`，四张透明 PNG 各自对应一个码位，双字也只发送一个码位。调用时保持白色以保留原色，避免粗体、斜体和额外换行。蓝图第 6 章的示例 ID 请换成下表的实际 ID。

| 标题 | 码位 | 声音事件 |
|---|---|---|
| 危 | U+E001 | `wintertown:fx.warn` |
| 破盾 | U+E002 | `wintertown:fx.guard_break` |
| 讨伐 | U+E003 | `wintertown:fx.boss_slain` |
| 死 | U+E004 | `wintertown:fx.player_death` |
| 聚箱 | 仅音效 | `wintertown:fx.chest_gather` |

下列命令供隔离测试世界内的玩家本人试播。资源包不包含触发逻辑。对照[熔岩模拟](previews/fx_dark.png)与[雪地模拟](previews/fx_light.png)，按从左至右、从上至下的顺序检查四个码位。

```mcfunction
/title @s times 2 12 4
/title @s title {"text":"\uE001","font":"wintertown:fx","color":"white"}
/playsound wintertown:fx.warn master @s ~ ~ ~ 1 1
```

两个资源包均需由集成端收录、启用。基线的忽略规则会排除首领资源包中的新文件，后续增加素材时要检查 Git 清单。验证依赖 Python 3、Pillow、NumPy、FFmpeg（含 ebur128 滤镜）及 ffprobe，在仓库根执行 `py -3 docs/wintertown/quest-art/verify.py`。

## 接入步骤

1. 把 [WinterTown-Quests-Art](../../../client/resourcepacks/WinterTown-Quests-Art/) 作为独立客户端资源包，根目录直接含 `pack.mcmeta` 与 `assets/`。在保留原汉化包的同时启用它。文件夹模式的选项值为 `file/WinterTown-Quests-Art`。当前基线的 `alpha/options.txt` 未启用此包，构建收录、客户端启用及章节合并留给集成阶段。
2. 打开 [images.json](images.json)，复制对应键下的对象成员到章节根。外层的 `g00` 等键只用于查找。已有 `tags` 时去重追加 `wintertown_quest_art`，已有 `images` 时按 `image` 更新或新增一项，保留其他内容。勿重复写同名键。无需新任务、点击动作或依赖。服务端同步章节定义，图片留在客户端。
3. 下表链接打开模拟预览。背景不含文字、线路或节点。预览图不进包。核对实际节点和链接的范围后，按下文等比调整。移除时只撤回对应背景项和此次添加的标签。

```json
{
  "tags": ["wintertown_quest_art"],
  "images": [{
    "x": 0.0, "y": 0.0, "width": 22.0, "height": 12.375,
    "rotation": 0.0,
    "image": "wintertown:textures/quests/bg/bg_g00_wintertown.png",
    "alpha": 125, "order": -10
  }]
}
```

| 索引及模拟图 | 主题 | `wintertown:textures/quests/bg/` 下的文件 | 宽 × 高 |
|---|---|---|---|
| [G00](previews/g00.png) | 冬日小镇 | `bg_g00_wintertown.png` | 22 × 12.375 |
| [B00](previews/b00.png) | 诸界首领讨伐录 | `bg_b00_boss_hall.png` | 24 × 13.5 |
| [A01](previews/a01.png) | 永恒星光 | `bg_a01_starlight.png` | 22 × 12.375 |
| [A02](previews/a02.png) | 普通天境 | `bg_a02_aether.png` | 22 × 12.375 |
| [A03](previews/a03.png) | 深暗之园 | `bg_a03_undergarden.png` | 22 × 12.375 |
| [A04](previews/a04.png) | 暮色森林 | `bg_a04_twilight.png` | 22 × 12.375 |
| [A05](previews/a05.png) | 灾变 | `bg_a05_cataclysm.png` | 22 × 12.375 |
| [A06](previews/a06.png) | 诡厄巫法 | `bg_a06_goety.png` | 22 × 12.375 |
| [L00](previews/l00.png) | 生活与机械总览 | `bg_l00_town_life.png` | 22 × 12.375 |
| [L01](previews/l01.png) | 农夫乐事 | `bg_l01_farm.png` | 22 × 12.375 |
| [L02](previews/l02.png) | 机械动力与货币商店 | `bg_l02_market.png` | 22 × 12.375 |
| [L03](previews/l03.png) | 建筑与家具 | `bg_l03_furniture.png` | 22 × 12.375 |
| [L04](previews/l04.png) | 出行与探险 | `bg_l04_expedition.png` | 22 × 12.375 |
| [L05](previews/l05.png) | 匠魂锻造与平地工具 | `bg_l05_forge.png` | 22 × 12.375 |
| [C01](previews/c01.png) | 饰品全收集 | `bg_c01_relics.png` | 22 × 12.375 |
| [C02](previews/c02.png) | 武器全收集 | `bg_c02_armory.png` | 22 × 12.375 |
| [C03](previews/c03.png) | 美食与菜品全收集 | `bg_c03_cuisine.png` | 22 × 12.375 |
| [C04](previews/c04.png) | 机械动力核心模块速查 | `bg_c04_machinery.png` | 22 × 12.375 |

## 坐标与绘制

- `images` 是复合对象列表。`image` 用带命名空间和 `.png` 的资源路径，FTB Library 按 ImageIcon 加载。`x, y, width, height, rotation` 按 double 读取。这里省略 `corner`，无旋转时以图片中心定位，右为正 X，下为正 Y。`rotation` 单位为度，编辑器范围 −180 至 180。不要省略宽高。背景随任务画布移动缩放，参与边界计算。
- 设缩放为 z，按钮基准边长 b = 1.5z，间距 s = z × quest_spacing / 4。位置差一格相距 b+s，图片宽高乘 b 后各自取整。默认主题 quest_spacing = 1，所以每格等于 7/6 个按钮边长。普通页样例最外节点中心在 x = ±6，计入单位节点自身后总宽约 15 个按钮边长。22 宽对应额外 6 格。B00 增高以容纳 y = ±4 的纵向路线，并预留分叉空间。
- 若要重新适配，先取任务与链接**中心**横纵跨度 dx、dy，以两轴包围框中点为图片中心。按单位节点估算宽度至少为 `max(1+(dx+4)*7/6, (1+(dy+2)*7/6)*16/9)`，高度取宽度 × 9/16。大节点、标题、非默认间距需另留空间。优先保持 16:9，避免纵向路线被切。FTB 的宽高修正是编辑操作，不能靠虚构的自动修正字段。
- `alpha` 为整数，编辑器范围 0–255，缺省 255，数值越小越透明。此处用 125 与 PNG 自身透明度叠加。整数 `order` 默认 0，图片彼此按升序加入，背景取 −10。**普通依赖线先画，随后是图片、任务和链接**。负值不能把图移到依赖线后。勿加不透明底板。留空点击与悬停内容，编辑态操作另验。
- 章节根的 `tags` 是字符串列表。资源包中的 [主题规则](../../../client/resourcepacks/WinterTown-Quests-Art/assets/ftbquests/ftb_quests_theme.txt) 以 `[#wintertown_quest_art]` 匹配挂接章，只设置普通已完成线与未完成线颜色。没有标签就不应用该规则。勿把配色属性放入图片对象。高亮、弱化、连线纹理和其他资源包的影响见[待验项](CHECKS.md)。
