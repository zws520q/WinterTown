schedule function wintertown_adventure:pulse 4t replace
execute store result score #now wt_seen run time query gametime
execute as @a at @s as @e[type=twilightforest:naga,distance=..64] at @s unless score @s wt_seen = #now wt_seen run function wintertown_adventure:fx/naga/watch
execute as @a at @s as @e[type=eternal_starlight:starlight_golem,distance=..64] at @s unless score @s wt_seen = #now wt_seen run function wintertown_adventure:fx/golem/watch
execute as @a at @s as @e[type=cataclysm:ignis,distance=..64] at @s unless score @s wt_seen = #now wt_seen run function wintertown_adventure:fx/ignis/watch
execute as @a at @s as @e[type=goety:apostle,distance=..64] at @s unless score @s wt_seen = #now wt_seen run function wintertown_adventure:fx/apostle/watch
execute as @a at @s as @e[type=marker,tag=wt_loc,distance=..96] unless score @s wt_seen = #now wt_seen run function wintertown_adventure:fx/expire
execute as @a at @s as @e[type=marker,tag=wt_anim,distance=..96] at @s unless score @s wt_seen = #now wt_seen run function wintertown_adventure:fx/frame
execute as @a at @s as @e[type=wither_skeleton,tag=wt_echo,tag=!wt_rage,distance=..48] at @s store result score @s wt_phase run data get entity @s Health
execute as @a at @s as @e[type=wither_skeleton,tag=wt_echo,tag=!wt_rage,distance=..48,scores={wt_phase=1..120}] at @s run function wintertown_adventure:crown/rage
