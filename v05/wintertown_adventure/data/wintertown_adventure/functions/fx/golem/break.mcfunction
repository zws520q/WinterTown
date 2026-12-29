scoreboard players add #guard wt_seen 1
title @a[distance=..48,tag=!wt_quiet] times 2 10 4
scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 100
title @a[distance=..48,tag=!wt_quiet] title {"font": "wintertown:fx", "text": "\ue002"}
playsound wintertown:fx.guard_break master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 1 1 0.65
particle soul_fire_flame ~2.000 ~1 ~0.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~1.732 ~1 ~1.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~1.000 ~1 ~1.732 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~0.000 ~1 ~2.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~-1.000 ~1 ~1.732 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~-1.732 ~1 ~1.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~-2.000 ~1 ~0.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~-1.732 ~1 ~-1.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~-1.000 ~1 ~-1.732 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~-0.000 ~1 ~-2.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~1.000 ~1 ~-1.732 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
particle soul_fire_flame ~1.732 ~1 ~-1.000 0 0 0 0 1 normal @a[distance=..48,tag=!wt_quiet]
