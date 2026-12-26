scoreboard players set @s wt_crown 0
tag @s remove wt_roof
execute if predicate wintertown_adventure:roof if block ~ ~-1 ~ gold_block if entity @s[advancements={twilightforest:progress_troll=true},nbt={Inventory:[{id:"twilightforest:giant_pickaxe"},{id:"twilightforest:lamp_of_cinders"}]}] run function wintertown_adventure:crown/altar
execute unless entity @s[tag=wt_roof] run tellraw @s {"text":"带上巨人镐和余烬之灯，站到最终城堡屋顶紫色力场旁的金块上。"}
execute if entity @s[tag=wt_roof] if entity @e[tag=wt_echo,distance=..96] run tellraw @s {"text":"附近已有暮色残响。"}
execute if entity @s[tag=wt_roof] unless entity @e[tag=wt_echo,distance=..96] align xyz positioned ~0.5 ~ ~0.5 run function wintertown_adventure:crown/start
tag @s remove wt_roof
