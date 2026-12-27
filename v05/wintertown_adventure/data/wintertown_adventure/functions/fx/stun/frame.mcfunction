execute if score @s wt_frame matches 1 unless entity @e[type=twilightforest:naga,distance=..6,nbt={HurtTime:10s}] unless entity @e[type=twilightforest:naga,distance=..6,nbt={HurtTime:9s}] unless entity @e[type=twilightforest:naga,distance=..6,nbt={HurtTime:8s}] unless entity @e[type=twilightforest:naga,distance=..6,nbt={HurtTime:7s}] unless entity @e[type=twilightforest:naga,distance=..6,nbt={HurtTime:6s}] run tag @s add wt_miss
execute unless entity @s[tag=wt_miss] at @e[type=twilightforest:naga,distance=..7,sort=nearest,limit=1] run function wintertown_adventure:fx/naga/stars
kill @s[tag=wt_miss]
kill @s[scores={wt_frame=10..}]
