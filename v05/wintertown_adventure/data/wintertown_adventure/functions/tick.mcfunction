scoreboard players enable @a wt_fx_toggle
execute as @a[scores={wt_fx_toggle=1..}] run function wintertown_adventure:fx/toggle
execute as @a[scores={wt_dead=1..}] at @s run function wintertown_adventure:fx/death
scoreboard players enable @a wt_crown
execute as @a[scores={wt_crown=1..}] at @s run function wintertown_adventure:crown/try
