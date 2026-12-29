scoreboard players set @s wf_intro 0
playsound wintertown:fx.chime master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 1.14 0.42
execute if entity @s[type=twilightforest:alpha_yeti] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:alpha_yeti] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:alpha_yeti] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u98ce\u96ea\u5486\u54ee \u00b7 \u96ea\u602a\u9996\u9886", "color": "#6bb9ff"}
execute if entity @s[type=twilightforest:alpha_yeti] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#6bb9ff"}
execute if entity @s[type=twilightforest:snow_queen] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:snow_queen] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:snow_queen] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u6781\u5149\u4e4b\u51a0 \u00b7 \u51b0\u96ea\u5973\u738b", "color": "#6bb9ff"}
execute if entity @s[type=twilightforest:snow_queen] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#6bb9ff"}
execute if entity @s[type=cataclysm:maledictus] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:maledictus] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:maledictus] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u5bd2\u72f1 \u00b7 \u8bc5\u5492\u4e4b\u738b", "color": "#6bb9ff"}
execute if entity @s[type=cataclysm:maledictus] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#6bb9ff"}
