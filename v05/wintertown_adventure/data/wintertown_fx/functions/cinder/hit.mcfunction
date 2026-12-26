playsound wintertown:fx.fracture master @a[distance=..48,tag=!wt_mute] ~ ~ ~ 0.72 0.98 0.42
execute as @a[distance=..48,tag=!wt_quiet,scores={wf_budget=42..}] run function wintertown_fx:draw/cinder/hit
