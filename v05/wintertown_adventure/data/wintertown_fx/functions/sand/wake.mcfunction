scoreboard players set @s wf_intro 0
playsound wintertown:fx.horn master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 1.1 0.42
execute if entity @s[type=cataclysm:ancient_remnant] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:ancient_remnant] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:ancient_remnant] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u6c99\u6d77\u738b\u9675 \u00b7 \u8fdc\u53e4\u9057\u9b42", "color": "#da8540"}
execute if entity @s[type=cataclysm:ancient_remnant] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#da8540"}
execute if entity @s[type=cataclysm:the_harbinger] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:the_harbinger] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:the_harbinger] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u8352\u571f\u91cd\u70ae \u00b7 \u5148\u9a71\u8005", "color": "#da8540"}
execute if entity @s[type=cataclysm:the_harbinger] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#da8540"}
