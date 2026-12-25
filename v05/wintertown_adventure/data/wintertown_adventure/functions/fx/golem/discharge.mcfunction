advancement revoke @s only wintertown_adventure:fx/golem/discharge
execute as @e[type=eternal_starlight:starlight_golem,distance=..48,nbt={phase:0},sort=nearest,limit=1] at @s if data entity @s initial_pos run function wintertown_adventure:fx/golem/origin
