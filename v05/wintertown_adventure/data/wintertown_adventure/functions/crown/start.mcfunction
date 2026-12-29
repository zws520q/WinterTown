execute unless entity @e[tag=wt_throne,distance=..96] run summon marker ~ ~ ~ {Tags:["wt_throne"]}
summon wither_skeleton ~ ~ ~ {Tags:["wt_echo"],CustomName:'{"text":"暮色残响","color":"dark_purple"}',CustomNameVisible:1b,PersistenceRequired:1b,Health:240f,Attributes:[{Name:"minecraft:generic.max_health",Base:240d},{Name:"minecraft:generic.movement_speed",Base:0.31d},{Name:"minecraft:generic.follow_range",Base:48d},{Name:"minecraft:generic.knockback_resistance",Base:0.8d}],HandItems:[{id:"minecraft:iron_sword",Count:1b},{}],HandDropChances:[0f,0f],ArmorItems:[{},{},{},{id:"minecraft:golden_helmet",Count:1b}],ArmorDropChances:[0f,0f,0f,0f],DeathLootTable:"minecraft:empty"}
execute as @e[tag=wt_echo,distance=..2,limit=1] run function wintertown_adventure:crown/guards
title @a[distance=..48,tag=!wt_quiet] times 2 12 4
scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 100
title @a[distance=..48,tag=!wt_quiet] title {"font": "wintertown:fx", "text": "\ue001"}
playsound wintertown:fx.warn master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 1 1 0.65
