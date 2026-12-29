scoreboard players set @s wf_intro 0
playsound wintertown:fx.horn master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 0.9 0.42
execute if entity @s[type=undergarden:forgotten_guardian] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=undergarden:forgotten_guardian] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=undergarden:forgotten_guardian] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u9057\u5fc6\u5b88\u536b \u00b7 \u5fd8\u5374\u4e4b\u95e8", "color": "#20cacc"}
execute if entity @s[type=undergarden:forgotten_guardian] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#20cacc"}
