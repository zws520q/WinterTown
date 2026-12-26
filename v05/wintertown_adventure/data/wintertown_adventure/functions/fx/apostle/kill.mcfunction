advancement revoke @s only wintertown_adventure:fx/apostle/kill
function wintertown_adventure:fx/announce
execute unless entity @e[type=marker,tag=wt_apostle,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/apostle/finish
execute at @e[type=marker,tag=wt_apostle,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/apostle/finish
kill @e[type=marker,tag=wt_apostle,distance=..80,sort=nearest,limit=1]
