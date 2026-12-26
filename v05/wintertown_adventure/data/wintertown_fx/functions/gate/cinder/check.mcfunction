execute unless dimension minecraft:the_nether run scoreboard players set @s wf_dim 0
execute if score @s wf_dim matches 4 run function wintertown_fx:gate/cinder/step
