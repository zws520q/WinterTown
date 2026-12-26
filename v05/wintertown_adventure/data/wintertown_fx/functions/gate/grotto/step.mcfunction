execute if score @s wf_entry matches 0 run playsound wintertown:fx.grotto master @s[tag=!wt_mute] ~ ~ ~ 0.72 1 0.42
execute if score @s wf_entry matches 0..40 unless entity @s[tag=wt_quiet] run function wintertown_fx:gate/grotto/animate
execute if score @s wf_entry matches 41 if score #beat wf_time matches 0 run particle minecraft:soul_fire_flame ~ ~1.4 ~ 1.7 0.65 1.7 0.005 1 normal @s[tag=!wt_quiet]
execute if score @s wf_entry matches ..40 run scoreboard players add @s wf_entry 1
