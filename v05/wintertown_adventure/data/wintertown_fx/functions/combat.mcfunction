execute unless score @s wf_intro matches 0 if score #beat wf_time matches 0 run function wintertown_fx:sample
execute unless score @s wf_intro matches 0 if score #beat wf_time matches 3 run function wintertown_fx:sample
execute if score @s wf_style matches 1 run function wintertown_fx:grove/live
execute if score @s wf_style matches 2 run function wintertown_fx:grotto/live
execute if score @s wf_style matches 3 run function wintertown_fx:halo/live
execute if score @s wf_style matches 4 run function wintertown_fx:cinder/live
execute if score @s wf_style matches 5 run function wintertown_fx:orbit/live
execute if score @s wf_style matches 6 run function wintertown_fx:tide/live
execute if score @s wf_style matches 7 run function wintertown_fx:sand/live
execute if score @s wf_style matches 8 run function wintertown_fx:frost/live
execute if score @s wf_style matches 9 run function wintertown_fx:hex/live
execute if score @s wf_intro matches ..11 run scoreboard players add @s wf_intro 1
execute if score @s wf_wave matches ..4 run scoreboard players add @s wf_wave 1
execute if score @s wf_cd matches 1.. run scoreboard players remove @s wf_cd 1
execute if score @s wf_queue matches 1 if score @s wf_wave matches 5 run function wintertown_fx:phase
