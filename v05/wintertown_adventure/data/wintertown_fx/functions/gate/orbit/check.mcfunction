execute unless dimension minecraft:the_end run scoreboard players set @s wf_dim 0
execute if score @s wf_dim matches 5 run function wintertown_fx:gate/orbit/step
