scoreboard players operation @s wb_hit = #now wf_time
playsound wintertown:fx.guard_hydra master @a[distance=..24,tag=!wt_mute] ~ ~ ~ 0.82 1 .14
execute rotated ~ 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=20..}] run function wintertown_fx:draw/break/hydra
