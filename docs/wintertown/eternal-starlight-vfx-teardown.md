# 星光之后 · 从门面到战斗读秒

## 证据与边界

检查对象为 WinterTown-0.5.2 实装的 `EternalStarlight-0.9.2.jar`，SHA-256 为 `3B7B484801A2665958A65756AD76C3C2DF3E964F487BF670E75F086E3FF91103`。用 Python zipfile 读取资源与类目录，用 JDK 17 `javap -classpath <jar> -p -c <类全名>` 看控制流。类名前缀为 `cn.leolezury.eternalstarlight.common`。以下仅作静态分析。没有导入原作图像、着色器或音轨。帧率、光影兼容与玩家听感待实机验证。

## 门的三个尺度

1. **远看轮廓，近看相位。** `block.ESPortalBlock` 和 `client.renderer.blockentity.ESPortalRenderer` 都读取 enablePortalShader。渲染器用 CENTER 判中心，SIZE 与 AXIS 决定尺度和朝向。检查 `assets/eternal_starlight/shaders/core/rendertype_starlight_portal.fsh` 可见围绕 UV 中心的极坐标，两个低频大瓣和两个高频细边以相反方向、不同速度摆动。半径平滑阈值叠中心软核，近黑灰底上两道偏蓝亮边，末端乘雾衰减。剪影的慢变提供稳定注视点，细边高速变化给出能量流向。
2. **走过门，景深接棒。** `client.ESDimensionSpecialEffects` 缓存上一雾色，插值权重为 min(1, Δ秒 / 10)，每次更新重新取样。蓝通道亮度下限 0.09，红绿为 0.06，暗处仍有冷色。天空另有 ESSkyRenderer 与 dead_star.png。门面、近景微粒、远景色温可分别控制。51 份粒子定义、113 张粒子贴图中可见双帧 stardust、gathering_energy、ring_explosion、advanced_glow 等；资产存在不能证明进门时全部播放。
3. **声场交接。** 75 份 sounds 目录文件中有维度、群系和首领音乐，sounds.json 单列 music.dimension、八种 music.biome.*、三种 music.boss.*，另有 BossMusicSoundInstance 管理战斗层。未发现可直接归因于每次入维的同名 portal 声事件。我们的设计让短促起音标记抵达，延迟泛音拓宽空间，尾音在常驻光点前消散，给原生环境留出余量。

## 战斗读秒

|证据（entity.living.boss 下）|玩家可读的信号|冬镇转译|
|---|---|---|
|creeper.SolarCreeperIntroPhase 在行为计时前 84 刻内用从 10 往 3 收紧的间距发 RIPPLE|先疏后密，提示蓄力|竖束固定目标，三次外推描边范围|
|golem.StarlightGolemLaserBeamPhase 在行为第 60 刻发 PREPARE_BEAM 并生成 GolemLaserBeam，另有光束渲染器和 laser_beam.hum|音头指示时机，持续线指示方向|保留原包技能预警；通用血线事件只提示压力变化，不推断 AI 下一招|
|StarlightGolem 有攻击能量、格挡音 STARLIGHT_GOLEM_BLOCK、ENERGY 与 RingExplosionParticleOptions.ENERGY，monstrosity.LunarMonstrosityStunPhase 单列硬直|格挡短响和持续蓄能可区分|8% 突降用短金属裂响，66% / 33% 变奏用低频冲击、危字与外推波|
|creeper.SolarCreeperSupernovaPhase 使用 ORBITAL_FLARE，另有 ExplosionShockParticleOptions 与多帧 starfire_explosion|径向扩张比均匀撒点更能体现冲量|0 / 8 / 16 刻收束、球面爆散、垂直余辉，铃声落在最后一拍|

血线比例、重创阈值和三段讨伐均为冬镇创作。原作的超新星是技能证据，不能据此断言所有首领死亡都触发星爆。

## 在 1.20.1 上落地

沿用 Paxi 的 wintertown_adventure 与资源包 WinterTown-Boss-FX。构建期算好三角函数和等面积球面点，运行时按刻选择短函数。只用原版粒子和位图字体，无替换渲染管线、后处理或新增模组依赖。Embeddium / Oculus 下粒子亮度、透明排序和削减设置仍须验收。维度 ID 为 eternal_starlight:starlight 时让出舞台。

|场景|近景几何与色温|听觉标志|
|---|---|---|
|暮色森林|翡翠与蜜金两层萤火反旋，孢子抬升|拨弦后接风铃|
|深暗之园|幽青水波推远，深碧螺旋拔起|低频拍音加洞壁回声|
|天境|金白双翼左右展开，羽尖上扬|高钟泛音渐入|
|下界|赤橙锯齿环随脉冲起伏|短促火噪与低鼓|
|末地|紫金倾斜轨道互相穿越|悬浮泛音|
|灾变|焰峰、潮汐、沙棱、寒晶依首领分流|低号角定拍|
|诡厄巫法|紫红瓣状符环，内外半径错位|低音与微失谐尾波|

视觉层按玩家筛选，静音和仅音效沿用旧标签。沉静期每六刻只留一个环境点。局部短音按声源定位，领域不循环播放背景音乐。验收重点为同场不同开关、跨维取消、同时过双线、同种多目标、王冠奖励和卸载重载。

## 实现与复核

### 轨迹复核

天境羽根离中轴至少 1.35 格，末地两道倾斜星轨离中心至少 2.33 格。两者均将辅助粒子移到弧线上，单帧 18 粒。1.20.1 的彩尘指令没有透明度参数，游戏中用粒径与发射密度控制遮挡。展板按帧龄和阶段调亮度，用滤色混合保留轮廓。俯视和轴测图按列标注格距，讨伐参考圈位于球心高度，其他圈位于地面。

|阶段|发射几何|单帧粒子数|
|---|---|---|
|觉醒|半径 1.6、2.3、3 格的四芒或六芒星阵，双螺旋分三段升至 6.23 格|32|
|领域|半径 1.8 和 2.32 格的反旋弧带，每 6 刻前进一步|5|
|转阶段|外缘半径 3.6、6、8.4 格，内缘为外缘的 75%，双波前错半个采样间隔|54 / 48 / 48|
|重创|六道放射裂纹，每道六点，碎屑靠近末端|42|
|讨伐|内收后铺开半径 4.75 格的 56 点球壳，最后升起 12 格光柱|24 / 24 / 62 / 53|

### 运行与验收

- `v05/wintertown_adventure/data/minecraft/tags/functions` 先跑原包，再跑 wintertown_fx。个人开关沿用完整、仅声音、静音三档。新层不修改 wt_mode 或 wt_fx_toggle。玩家进入任一目标维度时 changed_dimension 进度自行撤销，随后 0–40 刻每 4 刻取一帧，换维取消。入维单帧最多 24 粒，常驻每 6 刻 1 粒。
- 首次发现 36 格内非旁观、未静音玩家时觉醒。48 格内每个实体每刻只处理一次，领域每 6 刻 5 粒。按观看者预扣整帧开销，每人每刻最多 104 个新增战斗粒子，超出即跳过该帧。入维同时发生时两层合计最多 128 个。原包、其他模组、客户端粒子寿命和二次渲染不计入该数。
- Health 和 attribute get minecraft:generic.max_health 同取千分单位，后者包括属性修饰器。每 3 刻比较交叉乘积，避免先做整数百分比截断。最大生命超过 21474.836 时跳过乘法以防计分板溢出。连过两线排队播放，回血不重置标签。重创取两次采样之间的净损失，冷却 9 刻。
- 1.20.1 的 player_killed_entity 奖励函数在击杀者上下文执行。每个被跟踪实体拥有专属编号，临时 marker 每刻跟随，击杀时匹配类型、编号和存活状态，以最近一次采样位置演出。高速位移可相差一刻。没有有效定位、玩家归属击杀或附近观众时不补播，避免把玩家坐标当死亡点。未刷新的定位点在清理时删除，星爆在第 16 刻后删除，卸载期间不强制加载，重载按游戏时间过期。王冠只认带 wt_echo 的凋灵骷髅。
- 天境附属在 `data/wintertown_fx/tags/entity_types/aether_bosses.json` 的 values 加入一个注册 ID 即继承天境色板、通用副标题和全部阶段。tracked_bosses 通过嵌套标签引用它，生成器读取并保留手工条目。灾变与诡厄巫法属于派系，没有虚构入维 ID。
- 在仓库根用 `py -3 -B tools/test_v06_vfx.py -v` 校验。可通过 WT_VFX_CLIENT、WT_VFX_SERVER、WT_VFX_JAVA 指定客户端版本目录、原版 1.20.1 服务端整包和 Java 17。Brigadier 只解析语法，模组实体及方块参数在内存中用同类原版项代入。实体另查实装注册类、语言键及已有 s6 注册表。测试不启动服务端。
- 生成预览用 `py -3 -B tools/v06_showcase.py C:\Users\hp\WinterTownLab\v06-vfx`。数据和音效生成器分别为 tools/v06_vfx.py 与 tools/v06_sound.py，参数为临时 data 和 assets/wintertown 输出目录。需要 Python、NumPy、Pillow、FFmpeg、ffprobe 和微软雅黑。
