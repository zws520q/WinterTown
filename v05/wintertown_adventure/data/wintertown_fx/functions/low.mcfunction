tag @s add wf_33
scoreboard players set @s wf_queue 1
execute unless score @s wf_wave matches 0..4 run function wintertown_fx:phase
