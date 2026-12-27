scoreboard players operation @s wt_seen = #now wt_seen
execute unless entity @e[type=marker,tag=wt_apostle,distance=..12,sort=nearest,limit=1] run summon marker ~ ~ ~ {Tags:["wt_loc","wt_apostle"]}
tp @e[type=marker,tag=wt_apostle,distance=..12,sort=nearest,limit=1] ~ ~ ~
scoreboard players set @e[type=marker,tag=wt_apostle,distance=..12,sort=nearest,limit=1] wt_frame 3
