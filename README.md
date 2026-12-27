# 冬日小镇 · WinterTown

**[0.3.0-alpha 本地试玩](docs/ALPHA.md)**　用 PCL2 选择独立实例，按 K 打开中文任务书。首轮有 G00 首页、永恒星光、普通天境和四条生活路线。原有 Modrinth 构建保留为 0.2 基线，FTB 等四个附加文件单独核验。

[![Pack checks](https://github.com/zws520q/WinterTown/actions/workflows/check.yml/badge.svg)](https://github.com/zws520q/WinterTown/actions/workflows/check.yml)

给 3～5 个朋友一起玩的 Minecraft Java 长期生存整合包。有人守着河畔工厂做面包，有人修铁路、装饰小镇，有人伴随二十四节气耕种，有人跨进天境与深暗之园探险寻宝。日常建设不受战斗等级限制，进度任务可以自由选做。

**0.2.0 开发版（地形、四季与探险）**　Minecraft 1.20.1 · Forge 47.4.32 · Java 17 · PCL2。本阶段在保留 0.1.0 首版快照的基础上，完成了主世界地形与群系扩展、轻度二十四节气、第二个独立冒险维度（深暗之园）、主世界遗迹扩展、世界生成性能优化与双端配置打包。服务端已完成本机冷启动、热重启、空服暂停冻结节气与旧档副本回读验证。当前没有可供大家直接加入的公网服。永久主世界会在地形实机试玩和账号方案验证后另行建立。

## 第一次来

| 你想做什么 | 直接从这里开始 |
|---|---|
| 在 0.6.0 副本里体验居民与好友互动 | 按[试住指南](residents/README.md)安装后，拿纸潜行右键钟，开启[来客轮换和邀请入住](residents/VISITORS.md)。`/wttown` 看来客，`/wtorders` 看个人日常和好感。邀请薇薇安后可送礼、读她写给你的信。还可以[合做七份主线](residents/CONTACTQUESTS.md)、互寄包裹和救起队友。[实测记录](residents/TESTS.md) |
| 试玩首版快照 | 打开保留的 [0.1.0 快照包](WinterTown-0.1.0.mrpack) 并下载原始文件，用 PCL2 导入全新隔离实例。 |
| 试玩最新 0.2.0 开发版 | 按 [开发环境与联调](docs/SETUP.md) 运行 `py -3 tools/pack.py build`，用 PCL2 导入生成的 `dist/WinterTown-0.2.0-dev.mrpack`。 |
| 帮忙测试 | [领一项新手任务](https://github.com/zws520q/WinterTown/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22)，按验收清单反馈即可。 |
| 改翻译、任务或玩法 | 看 [贡献指南](CONTRIBUTING.md)，在 [Issues](https://github.com/zws520q/WinterTown/issues) 留言认领，从 main 开分支，通过 PR 合入。 |
| 搭开发服或复现环境 | [开发环境与联调](docs/SETUP.md) 包含安装、验证、备份和回退步骤。 |
| 遇到问题 | [提交反馈](https://github.com/zws520q/WinterTown/issues/new/choose)，带上版本和复现步骤，先给截图和日志脱敏。 |

## 现有玩法

| 路线 | 第一件事 | 合作目标 |
|---|---|---|
| 小镇食堂与四季农事 | 用 JEI 查铁刀、厨锅与节气日历的配方 | 原版与农夫乐事作物全年可种、应季加速，给队友准备探险口粮 |
| 河畔工厂 | 按住 W 看机械动力演示，做出传动杆和水车 | 接入搅拌器，依托平坦河谷规划面包房与货运铁路 |
| 镇中心与选址 | 做切石机与自然指南针，给仓库挂展示框 | 寻找平原河谷、铺路装修，立起小镇公共传送碑 |
| 异界与遗迹探索 | 带上探险家指南针并标记家园 | 探索 YUNG's / Structory 遗迹（Lootr 独立拾取），踏入天境与深暗之园 |

数据包 [wintertown](server/WinterTest/datapacks/wintertown/) 含聚餐在内共 18 个中文进度和 15 套节气轻四季增产规则。单人或新建服务器测试档需要[加入该数据包](docs/SETUP.md)。0.2 基线锁定 55 个模组，其中双端 46 个、客户端独有 6 个、服务端独有 3 个。[WinterTown-ZH](client/resourcepacks/WinterTown-ZH/) 提供补充简体中文翻译。游戏库、模组 JAR、存档、账号和个人配置均留在各自电脑。

## 版本与计划

| 阶段 | 工作与验收 |
|---|---|
| [0.1 联调与新人上手](https://github.com/zws520q/WinterTown/milestone/1) | 已补齐世界地图汉化、双端对齐与合作目标；PCL2 进服、真人暂停唤醒与双人拾取待真人验收。 |
| [0.2 地形、生态与探险](https://github.com/zws520q/WinterTown/milestone/2) | 已完成 Terralith + Tectonic、节气轻四季、深暗之园、遗迹扩展与性能优化的服务端实测；待客户端实机巡游验收。 |
| 0.3～0.5 玩法扩展 | RPG 和生活职业、经济与居民、建筑交通与数字仓储。 |
| 0.6～0.8 联机与优化 | 分类共享、混合认证、启动更新、汉化与画质、多人性能及异地恢复。 |
| 1.0 长期开服 | 按 3～5 人晚高峰实测选国内节点，验证离线暂停、自动恢复、数据迁移和长期成本后再开永久档。 |

## 维护入口

- [32 项设计约定](DESIGN.md) · [模组与版本来源](MODS.md) · [机器可读版本锁](versions.lock.json)
- [本机实测](TESTS.md) · [变更记录](CHANGES.md) · [所有里程碑](https://github.com/zws520q/WinterTown/milestones)
- [中文资源](client/resourcepacks/WinterTown-ZH/) · [服务器进度与节气数据包](server/WinterTest/datapacks/wintertown/) · [构建与检查脚本](tools/)

请在独立测试档开发。Git 不会备份建筑、背包与玩家数据。版本升级和世界刷新前先备份，再在副本上验证。
