execute unless score @s wb_tick = #last wf_time run function wintertown_fx:break/invalidate
scoreboard players operation @s wb_tick = #now wf_time
scoreboard players set @s wb_hp 0
execute store result score @s wb_hp run data get entity @s Health 1000
execute unless score @s wb_hp matches 1.. run function wintertown_fx:break/invalidate
execute if score @s wb_hp matches 1.. if entity @s[type=twilightforest:lich] run function wintertown_fx:break/lich/sample
execute if score @s wb_hp matches 1.. if entity @s[type=cataclysm:ignis] run function wintertown_fx:break/ignis/sample
execute if score @s wb_hp matches 1.. if entity @s[type=lost_aether_content:aerwhale_king] run function wintertown_fx:break/whale/sample
execute if score @s wb_hp matches 1.. if entity @s[type=goety:minister] run function wintertown_fx:break/staff/sample
execute if score @s wb_hp matches 1.. if entity @s[type=cataclysm:ender_guardian] run function wintertown_fx:break/helmet/sample
execute if score @s wb_hp matches 1.. if entity @s[type=twilightforest:hydra] run function wintertown_fx:break/hydra/sample
