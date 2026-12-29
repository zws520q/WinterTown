scoreboard players add @s wb_tail 1
execute if score @s wb_tail matches 4 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=32..}] run function wintertown_fx:draw/break/lich/rings
execute if score @s wb_tail matches 5 run scoreboard players set @a[distance=..32,tag=!wt_quiet] wb_notice 1
execute if score @s wb_tail matches 7 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=16..}] run function wintertown_fx:draw/break/lich/embers
execute if score @s wb_tail matches 7.. run scoreboard players set @s wb_tail 0
