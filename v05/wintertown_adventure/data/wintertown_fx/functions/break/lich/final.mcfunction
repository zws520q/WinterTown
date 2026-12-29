scoreboard players operation @s wb_hit = #now wf_time
scoreboard players set @s wb_tail 1
playsound wintertown:fx.shield_collapse master @a[distance=..24,tag=!wt_mute] ~ ~ ~ 1 1 .14
execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=40..}] run function wintertown_fx:draw/break/lich/final
execute if score @s wb_old matches 2.. run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=8..}] run function wintertown_fx:draw/break/lich/final_extra
