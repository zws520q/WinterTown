advancement revoke @s only wintertown_adventure:fx/naga/kill
function wintertown_adventure:fx/announce
execute unless entity @e[type=marker,tag=wt_naga,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/naga/finish
execute at @e[type=marker,tag=wt_naga,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/naga/finish
kill @e[type=marker,tag=wt_naga,distance=..80,sort=nearest,limit=1]
