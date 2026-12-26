scoreboard players set #found wf_id 1
tag @s remove wf_pin
tag @s add wf_burst
scoreboard players operation @s wf_stamp = #now wf_time
scoreboard players set @s wf_age 0
function wintertown_fx:end
