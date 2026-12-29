scoreboard players set @s wf_intro 0
playsound wintertown:fx.hex master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 1.02 0.42
execute if entity @s[type=twilightforest:lich] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:lich] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:lich] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u66ae\u5149\u5deb\u5996", "color": "#a474ff"}
execute if entity @s[type=twilightforest:lich] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#a474ff"}
execute if entity @s[type=twilightforest:knight_phantom] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:knight_phantom] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:knight_phantom] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u5e7d\u51a2 \u00b7 \u5e7b\u5f71\u9a91\u58eb", "color": "#a474ff"}
execute if entity @s[type=twilightforest:knight_phantom] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#a474ff"}
execute if entity @s[type=cataclysm:ender_guardian] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:ender_guardian] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:ender_guardian] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u865a\u7a7a\u58c1\u5792 \u00b7 \u672b\u5f71\u5b88\u536b", "color": "#a474ff"}
execute if entity @s[type=cataclysm:ender_guardian] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#a474ff"}
