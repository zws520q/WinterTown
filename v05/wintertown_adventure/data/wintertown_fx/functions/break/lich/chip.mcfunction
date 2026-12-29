scoreboard players operation @s wb_hit = #now wf_time
execute if score @s wb_now matches 1 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=20..}] run function wintertown_fx:draw/break/lich/chip1
execute if score @s wb_now matches 2 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=20..}] run function wintertown_fx:draw/break/lich/chip2
execute if score @s wb_now matches 3 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=20..}] run function wintertown_fx:draw/break/lich/chip3
execute if score @s wb_now matches 4 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=20..}] run function wintertown_fx:draw/break/lich/chip4
execute if score @s wb_now matches 5 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=20..}] run function wintertown_fx:draw/break/lich/chip5
scoreboard players operation #delta wb_now = @s wb_old
scoreboard players operation #delta wb_now -= @s wb_now
execute if score #delta wb_now matches 2.. run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=4..}] run function wintertown_fx:draw/break/lich/extra
execute if score @s wb_now matches 2.. run playsound wintertown:fx.shield_glass master @a[distance=..24,tag=!wt_mute] ~ ~ ~ 0.82 1 .14
execute if score @s wb_now matches 1 run playsound wintertown:fx.shield_glass master @a[distance=..24,tag=!wt_mute] ~ ~ ~ 0.92 1.45 .14
