scoreboard players set @s wf_intro 0
playsound wintertown:fx.horn master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 1.06 0.42
execute if entity @s[type=cataclysm:the_leviathan] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:the_leviathan] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:the_leviathan] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u6df1\u6d77\u4e4b\u566c \u00b7 \u5229\u7ef4\u5766", "color": "#286ddd"}
execute if entity @s[type=cataclysm:the_leviathan] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#286ddd"}
execute if entity @s[type=cataclysm:scylla] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=cataclysm:scylla] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=cataclysm:scylla] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u6012\u6d9b \u00b7 \u65af\u5e93\u62c9", "color": "#286ddd"}
execute if entity @s[type=cataclysm:scylla] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#286ddd"}
