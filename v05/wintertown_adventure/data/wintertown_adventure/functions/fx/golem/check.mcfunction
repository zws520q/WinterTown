data modify entity @s Pos[0] set from storage wintertown_adventure:temp origin.x
data modify entity @s Pos[1] set from storage wintertown_adventure:temp origin.y
data modify entity @s Pos[2] set from storage wintertown_adventure:temp origin.z
execute at @s run function wintertown_adventure:fx/golem/room
kill @s
