execute as @e[type=marker,tag=wf_pin] unless score @s wf_stamp = #now wf_time run kill @s
execute as @e[type=marker,tag=wf_burst] at @s run function wintertown_fx:age
