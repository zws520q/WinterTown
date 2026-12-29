scoreboard players operation #last wf_time = #now wf_time
execute store result score #now wf_time run time query gametime
scoreboard players add #beat wf_time 1
execute if score #beat wf_time matches 6.. run scoreboard players set #beat wf_time 0
execute if score #beat wf_time matches 0 run scoreboard players add #arc wf_time 1
execute if score #arc wf_time matches 3.. run scoreboard players set #arc wf_time 0
scoreboard players set @a[tag=!wt_quiet] wf_budget 104
scoreboard players add @a wb_hud 0
scoreboard players remove @a[scores={wb_hud=1..}] wb_hud 1
execute as @a[tag=!wt_mute,gamemode=!spectator] at @s unless dimension eternal_starlight:starlight as @e[type=#wintertown_fx:shield_bosses,distance=..48] at @s run function wintertown_fx:break/visit
execute as @a[scores={wf_dim=1}] at @s run function wintertown_fx:gate/grove/check
execute as @a[scores={wf_dim=2}] at @s run function wintertown_fx:gate/grotto/check
execute as @a[scores={wf_dim=3}] at @s run function wintertown_fx:gate/halo/check
execute as @a[scores={wf_dim=4}] at @s run function wintertown_fx:gate/cinder/check
execute as @a[scores={wf_dim=5}] at @s run function wintertown_fx:gate/orbit/check
execute as @a[tag=!wt_mute,gamemode=!spectator] at @s unless dimension eternal_starlight:starlight as @e[type=#wintertown_fx:tracked_bosses,distance=..48] at @s run function wintertown_fx:visit
execute as @a[tag=!wt_mute,gamemode=!spectator] at @s unless dimension eternal_starlight:starlight as @e[type=minecraft:wither_skeleton,tag=wt_echo,distance=..48] at @s run function wintertown_fx:visit
function wintertown_fx:cleanup
function wintertown_fx:break/hud
