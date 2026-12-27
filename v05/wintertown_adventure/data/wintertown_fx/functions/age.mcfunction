scoreboard players operation @s wf_age = #now wf_time
scoreboard players operation @s wf_age -= @s wf_stamp
execute if score @s wf_age matches 1..16 if entity @a[distance=..48,tag=!wt_mute] run function wintertown_fx:end
execute unless score @s wf_age matches 0..15 run kill @s
