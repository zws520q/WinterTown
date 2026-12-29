scoreboard players set @s wf_intro 0
playsound wintertown:fx.horn master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 0.98 0.42
execute if entity @s[type=twilightforest:hydra] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:hydra] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:hydra] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u6cbc\u6cfd\u711a\u98ce \u00b7 \u4e5d\u5934\u86c7", "color": "#ff4e19"}
execute if entity @s[type=twilightforest:hydra] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ff4e19"}
execute if entity @s[type=twilightforest:ur_ghast] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=twilightforest:ur_ghast] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=twilightforest:ur_ghast] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u9ad8\u5854\u4e4b\u6cea \u00b7 \u66ae\u521d\u6076\u9b42", "color": "#ff4e19"}
execute if entity @s[type=twilightforest:ur_ghast] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ff4e19"}
execute if entity @s[type=cataclysm:ignis] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:ignis] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:ignis] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u7194\u7089\u4e4b\u4e3b \u00b7 \u7130\u9b54", "color": "#ff4e19"}
execute if entity @s[type=cataclysm:ignis] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ff4e19"}
execute if entity @s[type=cataclysm:netherite_monstrosity] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:netherite_monstrosity] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:netherite_monstrosity] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u4e0b\u754c\u5408\u91d1\u5de8\u517d", "color": "#ff4e19"}
execute if entity @s[type=cataclysm:netherite_monstrosity] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ff4e19"}
