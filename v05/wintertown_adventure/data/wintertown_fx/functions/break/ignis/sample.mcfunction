scoreboard players set @s wb_ok 0
execute store success score @s wb_ok store result score @s wb_now run data get entity @s Shield_Durability 1
scoreboard players set @s wb_valid 0
execute if score @s wb_ok matches 1 if score @s wb_now matches 0..3 run scoreboard players set @s wb_valid 1
scoreboard players set @s wb_ok 0
execute store success score @s wb_ok store result score @s wb_aux run data get entity @s Is_Shield_Break 1
execute unless score @s wb_ok matches 1 run scoreboard players set @s wb_valid 0
execute unless score @s wb_aux matches 0..1 run scoreboard players set @s wb_valid 0
execute if score @s wb_valid matches 0 run function wintertown_fx:break/invalidate
execute if score @s wb_valid matches 1 run function wintertown_fx:break/ignis/update
