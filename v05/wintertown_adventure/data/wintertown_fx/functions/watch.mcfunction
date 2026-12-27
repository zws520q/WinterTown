execute unless score @s wf_seen = #last wf_time run scoreboard players reset @s wf_prev
scoreboard players operation @s wf_seen = #now wf_time
execute unless score @s wf_id matches 1.. run function wintertown_fx:identify
function wintertown_fx:follow
execute unless entity @s[tag=wf_live] if entity @a[tag=!wt_mute,distance=..36] run function wintertown_fx:wake
execute if entity @s[tag=wf_live] run function wintertown_fx:combat
