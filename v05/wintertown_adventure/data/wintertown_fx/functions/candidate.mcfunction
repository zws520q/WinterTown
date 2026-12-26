scoreboard players operation #id wf_id = @s wf_id
scoreboard players set #alive wf_id 0
execute as @e[type=#wintertown_fx:tracked_bosses,distance=..96] if score @s wf_id = #id wf_id run scoreboard players set #alive wf_id 1
execute as @e[type=minecraft:wither_skeleton,tag=wt_echo,distance=..96] if score @s wf_id = #id wf_id run scoreboard players set #alive wf_id 1
scoreboard players operation @s wf_age = #now wf_time
scoreboard players operation @s wf_age -= @s wf_stamp
execute if score #found wf_id matches 0 if score #alive wf_id matches 0 if score @s wf_age matches 0..1 run function wintertown_fx:finish
