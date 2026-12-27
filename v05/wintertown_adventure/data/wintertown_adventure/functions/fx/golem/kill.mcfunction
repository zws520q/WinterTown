advancement revoke @s only wintertown_adventure:fx/golem/kill
function wintertown_adventure:fx/announce
execute unless entity @e[type=marker,tag=wt_golem,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/golem/finish
execute at @e[type=marker,tag=wt_golem,distance=..80,sort=nearest,limit=1] run function wintertown_adventure:fx/golem/finish
kill @e[type=marker,tag=wt_golem,distance=..80,sort=nearest,limit=1]
