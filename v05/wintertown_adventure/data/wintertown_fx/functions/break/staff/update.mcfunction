execute if score @s wb_old matches 1 if score @s wb_now matches 0 run function wintertown_fx:break/staff/react
scoreboard players operation @s wb_old = @s wb_now
