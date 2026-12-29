execute if score @s wf_age matches 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/orbit/end0
execute if score @s wf_age matches 4 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/orbit/end4
execute if score @s wf_age matches 8 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=62..}] run function wintertown_fx:draw/orbit/end8
execute if score @s wf_age matches 16 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=53..}] run function wintertown_fx:draw/orbit/end16
execute if score @s wf_age matches 8 run playsound wintertown:fx.surge master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.44 1.22 0.42
execute if score @s wf_age matches 16 run scoreboard players set @a[distance=..48,tag=!wt_quiet] wb_hud 34
execute if score @s wf_age matches 16 run title @a[distance=..48,tag=!wt_quiet] times 2 24 6
execute if score @s wf_age matches 16 run title @a[distance=..48,tag=!wt_quiet] subtitle {"text": "\u661f\u706b\u957f\u660e", "color": "#a474ff"}
execute if score @s wf_age matches 16 run title @a[distance=..48,tag=!wt_quiet] title {"text": "\ue003", "color": "#a474ff", "font": "wintertown:fx"}
execute if score @s wf_age matches 16 run playsound wintertown:fx.zenith master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 1.02 0.42
