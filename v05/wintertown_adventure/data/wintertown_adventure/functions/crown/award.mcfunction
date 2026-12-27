kill @e[tag=wt_guard,distance=..80]
advancement grant @s only wintertown_adventure:twilight_crown
advancement grant @a[distance=..48,gamemode=!spectator] only wintertown_adventure:twilight_crown
tellraw @a [{"selector":"@s","color":"gold"},{"text":" 击败了暮色残响，王座纪念箱已开放。"}]
# wintertown_fx:slay/wither_skeleton handles the victory cue at the boss.
execute unless block ~ ~ ~ lootr:lootr_chest run setblock ~ ~ ~ lootr:lootr_chest{LootTable:"wintertown_adventure:chests/twilight_crown_reward"} keep
playsound wintertown:fx.chest_gather master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 1 1 0.65
