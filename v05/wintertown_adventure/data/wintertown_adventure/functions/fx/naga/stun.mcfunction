scoreboard players add #stun wt_seen 1
title @a[distance=..48,tag=!wt_quiet] times 2 14 4
scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 100
title @a[distance=..48,tag=!wt_quiet] title {"font": "wintertown:fx", "text": "\ue002"}
playsound wintertown:fx.guard_break master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 1 1 0.65
scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 60
title @a[distance=..48,tag=!wt_quiet] actionbar {"text":"娜迦已撞晕，趁机输出"}
