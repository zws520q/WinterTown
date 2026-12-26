execute unless dimension twilightforest:twilight_forest run scoreboard players set @s wf_dim 0
execute if score @s wf_dim matches 1 run function wintertown_fx:gate/grove/step
