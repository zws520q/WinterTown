scoreboard players set @s wf_intro 0
playsound wintertown:fx.hex master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 1.18 0.42
execute if entity @s[type=goety:apostle] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=goety:apostle] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=goety:apostle] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u8840\u6708 \u00b7 \u4f7f\u5f92", "color": "#ab46fe"}
execute if entity @s[type=goety:apostle] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ab46fe"}
execute if entity @s[type=goety:vizier] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=goety:vizier] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=goety:vizier] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u707e\u5384\u5bb0\u76f8 \u00b7 \u7ef4\u9f50\u5c14", "color": "#ab46fe"}
execute if entity @s[type=goety:vizier] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ab46fe"}
execute if entity @s[type=goety:ender_keeper] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=goety:ender_keeper] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=goety:ender_keeper] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u672b\u5f71\u5b88\u671b\u8005", "color": "#ab46fe"}
execute if entity @s[type=goety:ender_keeper] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ab46fe"}
execute if entity @s[type=goety:minister] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=goety:minister] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=goety:minister] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u9ed1\u5f25\u6492 \u00b7 \u707e\u5384\u6559\u7236", "color": "#ab46fe"}
execute if entity @s[type=goety:minister] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ab46fe"}
execute if entity @s[type=goety:hostile_redstone_monstrosity] run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if entity @s[type=goety:hostile_redstone_monstrosity] run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if entity @s[type=goety:hostile_redstone_monstrosity] run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u5492\u6838 \u00b7 \u7ea2\u77f3\u5de8\u517d", "color": "#ab46fe"}
execute if entity @s[type=goety:hostile_redstone_monstrosity] run title @a[distance=..48,tag=!wt_quiet] title {"text": " ", "color": "#ab46fe"}
