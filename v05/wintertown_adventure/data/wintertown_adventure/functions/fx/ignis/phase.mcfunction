execute if score @s wt_phase matches 0 if entity @s[nbt={BossPhase:1}] run function wintertown_adventure:fx/ignis/warn
execute if score @s wt_phase matches 0..1 if entity @s[nbt={BossPhase:2}] run function wintertown_adventure:fx/ignis/warn
execute store result score @s wt_phase run data get entity @s BossPhase
