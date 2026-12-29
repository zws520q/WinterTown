tag @s add wt_rage
effect give @s minecraft:speed 60 0 true
function wintertown_adventure:crown/guards
title @a[distance=..48,tag=!wt_quiet] times 2 12 4
scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 100
title @a[distance=..48,tag=!wt_quiet] title {"font": "wintertown:fx", "text": "\ue001"}
playsound wintertown:fx.warn master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 1 1 0.65
