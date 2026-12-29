scoreboard players set @s wf_intro 0
playsound wintertown:fx.chime master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 0.86 0.42
execute if entity @s[type=twilightforest:naga] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:naga] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:naga] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u5ead\u9662\u4e4b\u7259 \u00b7 \u5a1c\u8fe6", "color": "#35e4a6"}
execute if entity @s[type=twilightforest:naga] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#35e4a6"}
execute if entity @s[type=twilightforest:minoshroom] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:minoshroom] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:minoshroom] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u8ff7\u5bab\u4e4b\u89d2 \u00b7 \u7c73\u8bfa\u83c7", "color": "#35e4a6"}
execute if entity @s[type=twilightforest:minoshroom] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#35e4a6"}
execute if entity @s[type=minecraft:wither_skeleton] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=minecraft:wither_skeleton] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=minecraft:wither_skeleton] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u66ae\u8272\u738b\u51a0 \u00b7 \u66ae\u8272\u6b8b\u54cd", "color": "#35e4a6"}
execute if entity @s[type=minecraft:wither_skeleton] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#35e4a6"}
