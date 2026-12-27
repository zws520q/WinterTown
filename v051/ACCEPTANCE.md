# WinterTown 0.5.1 验收计划

基线 4658c8f8745a66770ed1ed664d571ec2e49c4df4，交付本地 zws520q/wt-051-eng。隔离根目录为 C:\Users\hp\WinterTownLab\v051-gate。

- 锁表与部署脚本检查 109 客、101 服，核对 6 个新增包的两端 SHA-512 和元数据，核对额外 10 心上限及过滤。
- Python 生成 6 份 gzip 结构，解析并对照本次 Forge 在线注册表逐状态校验，要求 100% 合法。仅管理 schematics/wintertown_starter。游戏内打印、运转待实测。
- 验证 L00/L02 奖励边界与 149/907/1290 历史 ID，基线 15 章 594 题及策划用 git 比对。
- 实启专服，到 Done 后控制台 stop，要求退出 0。以同一运行时注册表、食用属性、语言文件生成 catalog/catalog.json 和 catalog/catalog.md。
- 运行 test_pack、test_v04、test_v05、test_v051、pack check、quest-art、verify，要求逐项退出 0。隔离根下 evidence 保存命令、状态、哈希与注册数据，服务器 logs 保存日志。未出报告前均待验。
