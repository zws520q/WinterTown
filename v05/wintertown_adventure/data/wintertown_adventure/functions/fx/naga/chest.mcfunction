execute if block ~ ~ ~ air run setblock ~ ~ ~ lootr:lootr_chest{LootTable:"wintertown_adventure:chests/naga"} keep
execute unless block ~ ~ ~ lootr:lootr_chest if block ~ ~1 ~ air run setblock ~ ~1 ~ lootr:lootr_chest{LootTable:"wintertown_adventure:chests/naga"} keep
playsound wintertown:fx.chest_gather master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 1 1 0.6
kill @s
