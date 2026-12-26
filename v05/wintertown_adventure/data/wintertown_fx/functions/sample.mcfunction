execute store result score @s wf_hp run data get entity @s Health 1000
execute store result score @s wf_max run attribute @s minecraft:generic.max_health get 1000
execute if score @s wf_max matches 1..21474836 run function wintertown_fx:thresholds
