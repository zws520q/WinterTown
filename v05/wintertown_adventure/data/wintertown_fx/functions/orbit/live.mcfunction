execute if score #beat wf_time matches 0 if score #arc wf_time matches 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=5..}] run function wintertown_fx:draw/orbit/orbit0
execute if score @s wf_intro matches 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=33..}] run function wintertown_fx:draw/orbit/intro0
execute if score @s wf_wave matches 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=34..}] run function wintertown_fx:draw/orbit/wave0
execute if score #beat wf_time matches 0 if score #arc wf_time matches 1 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=5..}] run function wintertown_fx:draw/orbit/orbit1
execute if score @s wf_intro matches 4 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=33..}] run function wintertown_fx:draw/orbit/intro1
execute if score @s wf_wave matches 2 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/orbit/wave1
execute if score #beat wf_time matches 0 if score #arc wf_time matches 2 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=5..}] run function wintertown_fx:draw/orbit/orbit2
execute if score @s wf_intro matches 8 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=33..}] run function wintertown_fx:draw/orbit/intro2
execute if score @s wf_wave matches 4 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/orbit/wave2
execute if score @s wf_intro matches 11 run playsound wintertown:fx.veil master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.29 1.02 0.42
