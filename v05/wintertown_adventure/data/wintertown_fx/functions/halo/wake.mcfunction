scoreboard players set @s wf_intro 0
playsound wintertown:fx.chime master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 0.94 0.42
execute if entity @s[type=aether:slider] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=aether:slider] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=aether:slider] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u9752\u94dc\u4e4b\u5fc3 \u00b7 \u6ed1\u884c\u9b54\u77f3", "color": "#ffca5b"}
execute if entity @s[type=aether:slider] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ffca5b"}
execute if entity @s[type=aether:valkyrie_queen] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=aether:valkyrie_queen] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=aether:valkyrie_queen] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u767d\u94f6\u4e4b\u7ffc \u00b7 \u6b66\u795e\u5973\u738b", "color": "#ffca5b"}
execute if entity @s[type=aether:valkyrie_queen] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ffca5b"}
execute if entity @s[type=aether:sun_spirit] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=aether:sun_spirit] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=aether:sun_spirit] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u9ec4\u91d1\u4e4b\u5ea7 \u00b7 \u70c8\u9633\u5de8\u7075", "color": "#ffca5b"}
execute if entity @s[type=aether:sun_spirit] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ffca5b"}
execute if entity @s[tag=wf_live,type=!aether:slider,type=!aether:valkyrie_queen,type=!aether:sun_spirit] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[tag=wf_live,type=!aether:slider,type=!aether:valkyrie_queen,type=!aether:sun_spirit] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[tag=wf_live,type=!aether:slider,type=!aether:valkyrie_queen,type=!aether:sun_spirit] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u4e91\u7a79\u5b88\u62a4\u8005", "color": "#ffca5b"}
execute if entity @s[tag=wf_live,type=!aether:slider,type=!aether:valkyrie_queen,type=!aether:sun_spirit] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ffca5b"}
