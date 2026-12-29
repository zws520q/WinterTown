scoreboard players operation @s wb_hit = #now wf_time
execute if score @s wb_now matches 1..2 run playsound wintertown:fx.shield_slag master @a[distance=..24,tag=!wt_mute] ~ ~ ~ 0.82 1 .14
execute if score @s wb_now matches 3 run playsound wintertown:fx.shield_slag master @a[distance=..24,tag=!wt_mute] ~ ~ ~ 0.96 0.74 .14
execute if score @s wb_now matches 1..2 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=18..}] run function wintertown_fx:draw/break/ignis/chip
execute if score @s wb_now matches 3 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/break/ignis/full_crack
