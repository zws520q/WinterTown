playsound wintertown:fx.fracture master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 1.14 0.42
execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=20..}] run function wintertown_fx:draw/frost/hit
