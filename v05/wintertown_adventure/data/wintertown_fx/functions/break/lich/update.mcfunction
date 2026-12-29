execute if score @s wb_now > @s wb_old run scoreboard players set @s wb_tail 0
execute if score @s wb_old > @s wb_now if score @s wb_now matches 1..5 run function wintertown_fx:break/lich/chip
execute if score @s wb_old > @s wb_now if score @s wb_now matches 0 run function wintertown_fx:break/lich/final
scoreboard players operation @s wb_old = @s wb_now
execute if score @s wb_tail matches 1.. run function wintertown_fx:break/lich/tail
