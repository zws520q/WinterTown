scoreboard players operation @s wb_hit = #now wf_time
playsound wintertown:fx.guard_helmet master @a[distance=..24,tag=!wt_mute] ~ ~ ~ 0.82 1 .14
execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/break/helmet
