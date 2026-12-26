execute if score #beat wf_time matches 0 if score #arc wf_time matches 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=5..}] run function wintertown_fx:draw/grove/orbit0
execute if score @s wf_intro matches 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=33..}] run function wintertown_fx:draw/grove/intro0
execute if score @s wf_wave matches 0 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=34..}] run function wintertown_fx:draw/grove/wave0
execute if score #beat wf_time matches 0 if score #arc wf_time matches 1 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=5..}] run function wintertown_fx:draw/grove/orbit1
execute if score @s wf_intro matches 4 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=33..}] run function wintertown_fx:draw/grove/intro1
execute if score @s wf_wave matches 2 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/grove/wave1
execute if score #beat wf_time matches 0 if score #arc wf_time matches 2 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=5..}] run function wintertown_fx:draw/grove/orbit2
execute if score @s wf_intro matches 8 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=33..}] run function wintertown_fx:draw/grove/intro2
execute if score @s wf_wave matches 4 run execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=24..}] run function wintertown_fx:draw/grove/wave2
execute if score @s wf_intro matches 11 run playsound wintertown:fx.veil master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.29 0.86 0.42
