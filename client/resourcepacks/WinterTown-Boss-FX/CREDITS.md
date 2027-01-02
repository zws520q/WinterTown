# 冬日小镇 · 首领演出

WinterTown 项目原创。四张字形用自定笔画路径、变宽笔触、像素描边和固定种子的飞白绘制，未描摹游戏字标，未嵌入字体文件。音效用 NumPy 在 44,100 Hz 下合成正弦分音、滤波噪声、包络与短延迟反射，由 FFmpeg 的 libvorbis 编码为单声道 Ogg Vorbis。没有使用录音、采样库或现成曲目。这些 PNG 与 OGG 可随 WinterTown 复制、修改及再分发。

| 字体 wintertown:fx | textures/font 下的 PNG | 声音事件（命名空间 wintertown） | sounds/fx 下的 OGG | 合成设计 |
|---|---|---|---|---|
| U+E001 危 | warn.png | fx.warn | warn.ogg | 两次下扫鼓击，第二击落得更低 |
| U+E002 破盾 | guard_break.png | fx.guard_break | guard_break.ogg | 短促碎裂声与 766 Hz 金属余鸣 |
| U+E003 讨伐 | boss_slain.png | fx.boss_slain | boss_slain.ogg | 218 Hz 古钟后叠刀鸣 |
| U+E004 死 | player_death.png | fx.player_death | player_death.ogg | 103 Hz 低钟、微失谐与气声 |
| 无字形 | — | fx.chest_gather | chest_gather.ogg | 两段木扣声后接逐级上扬的风铃 |

资源路径均相对于 `assets/wintertown/`。本包只提供素材，触发、持续时间与个人开关由调用端控制。

v0.6 由 tools/v06_sound.py 以振荡器、噪声包络和延时合成，无外部采样。入维使用 grove.ogg、grotto.ogg、halo.ogg、cinder.ogg、orbit.ogg。登场使用 horn.ogg、chime.ogg、hex.ogg，领域起音使用 veil.ogg，转阶段、重创、讨伐分别使用 surge.ogg、fracture.ogg、zenith.ogg。各事件名为 fx. 加文件主名。


Original material effects synthesized in `tools/v06_sound.py` for the shield update.

- `shield_glass.ogg` and `shield_collapse.ogg` (lich glass shards and collapse).
- `shield_slag.ogg` and `shield_slag_end.ogg` (Ignis slag and shield-loss confirmation).
- `guard_gust.ogg`, `guard_staff.ogg`, `guard_helmet.ogg`, and `guard_hydra.ogg`
  (air impact, breaking wood, armor fragments, and hydra impact).

## CombatFX 0.3.0

Original procedural mono cues by WinterTown, generated with tools/v06_sound.py. No sampled source audio.

- `dodge_jade_a.ogg`, `dodge_jade_b.ogg`
- `parry_iron_a.ogg`, `parry_iron_b.ogg`
- `hit_lacquer_a.ogg`, `hit_lacquer_b.ogg`
- `victory_bell.ogg`, `peril_heart.ogg`, `peril_charge.ogg`

## CombatFX 0.4.0

story_moment.ogg 为项目原创风铃。用 tools/v06_sound.py --combat04 对战斗和剧情音做高频软化、有效片段响度约束和四倍过采样真峰值检查。

## CombatFX 0.5.0

`dodge_wind.ogg` 是本人完美闪避的 124 毫秒原创音效。以高频滤波噪声和短分音衰减合成破风与金属尾音，使用同一套编码和真峰值校验。

## Victory lettering

The four-character victory bitmap uses Zhi Mang Xing by Wei Zhimang. The complete SIL Open Font License 1.1 is included in ZhiMangXing-OFL.txt.
