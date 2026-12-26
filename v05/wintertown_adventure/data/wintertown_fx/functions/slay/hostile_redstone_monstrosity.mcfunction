advancement revoke @s only wintertown_fx:slay/hostile_redstone_monstrosity
scoreboard players set #found wf_id 0
execute at @s unless dimension eternal_starlight:starlight as @e[type=marker,tag=wf_pin,scores={wf_kind=46},distance=..96,sort=nearest] at @s run function wintertown_fx:candidate
function wintertown_adventure:fx/announce
