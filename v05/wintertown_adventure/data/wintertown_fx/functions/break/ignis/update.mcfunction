execute if score @s wb_prev_aux matches 0 if score @s wb_aux matches 1 run function wintertown_fx:break/ignis/down
execute if score @s wb_prev_aux matches 0 if score @s wb_aux matches 0 if score @s wb_old < @s wb_now run function wintertown_fx:break/ignis/chip
scoreboard players operation @s wb_prev_aux = @s wb_aux
scoreboard players operation @s wb_old = @s wb_now
