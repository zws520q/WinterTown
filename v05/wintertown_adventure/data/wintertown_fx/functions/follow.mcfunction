scoreboard players operation #id wf_id = @s wf_id
scoreboard players operation #kind wf_kind = @s wf_kind
scoreboard players operation #style wf_style = @s wf_style
scoreboard players set #bound wf_id 0
execute as @e[type=marker,tag=wf_pin,distance=..96] if score @s wf_id = #id wf_id run function wintertown_fx:move
execute if score #bound wf_id matches 0 summon minecraft:marker run function wintertown_fx:pin
