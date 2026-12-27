scoreboard players set @s wt_fx_toggle 0
scoreboard players add @s wt_mode 1
execute if score @s wt_mode matches 3.. run scoreboard players set @s wt_mode 0
tag @s remove wt_quiet
tag @s remove wt_mute
tag @s[scores={wt_mode=1..}] add wt_quiet
tag @s[scores={wt_mode=2}] add wt_mute
tellraw @s[scores={wt_mode=0}] {"text": "首领演出已切换为完整演出"}
tellraw @s[scores={wt_mode=1}] {"text": "首领演出已切换为仅音效"}
tellraw @s[scores={wt_mode=2}] {"text": "首领演出已切换为静音"}
