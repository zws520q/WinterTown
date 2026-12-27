advancement revoke @s only wintertown_adventure:fx/ignis/kill
function wintertown_adventure:fx/announce
execute unless entity @e[type=marker,tag=wt_ignis,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/ignis/finish
execute at @e[type=marker,tag=wt_ignis,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/ignis/finish
kill @e[type=marker,tag=wt_ignis,distance=..80,sort=nearest,limit=1]
