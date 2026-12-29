scoreboard players operation #hp wf_math = @s wf_hp
scoreboard players operation #hp wf_math *= #100 wf_math
scoreboard players operation #line wf_math = @s wf_max
scoreboard players operation #line wf_math *= #66 wf_math
execute unless entity @s[tag=wf_66] if score #hp wf_math <= #line wf_math run function wintertown_fx:high
scoreboard players operation #line wf_math = @s wf_max
scoreboard players operation #line wf_math *= #33 wf_math
execute unless entity @s[tag=wf_33] if score #hp wf_math <= #line wf_math run function wintertown_fx:low
scoreboard players operation #line wf_math = @s wf_max
scoreboard players operation #line wf_math *= #8 wf_math
scoreboard players operation #loss wf_math = @s wf_prev
scoreboard players operation #loss wf_math -= @s wf_hp
scoreboard players operation #loss wf_math *= #100 wf_math
execute if score @s wf_prev matches 1..21474836 unless score @s wf_cd matches 1.. if score #loss wf_math >= #line wf_math unless score @s wb_hit = #now wf_time run function wintertown_fx:hit
scoreboard players operation @s wf_prev = @s wf_hp
