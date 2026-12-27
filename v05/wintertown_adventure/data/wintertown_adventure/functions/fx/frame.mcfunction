scoreboard players operation @s wt_seen = #now wt_seen
scoreboard players add @s wt_frame 1
execute if entity @s[tag=wt_stun] run function wintertown_adventure:fx/stun/frame
execute if entity @s[tag=wt_gather] run function wintertown_adventure:fx/gather/frame
execute if entity @s[tag=wt_light] run function wintertown_adventure:fx/light/frame
