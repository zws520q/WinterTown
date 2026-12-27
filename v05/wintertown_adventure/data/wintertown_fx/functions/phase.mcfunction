scoreboard players set @s wf_queue 0
scoreboard players set @s wf_wave 0
execute if score @s wf_style matches 1 run function wintertown_fx:grove/phase
execute if score @s wf_style matches 2 run function wintertown_fx:grotto/phase
execute if score @s wf_style matches 3 run function wintertown_fx:halo/phase
execute if score @s wf_style matches 4 run function wintertown_fx:cinder/phase
execute if score @s wf_style matches 5 run function wintertown_fx:orbit/phase
execute if score @s wf_style matches 6 run function wintertown_fx:tide/phase
execute if score @s wf_style matches 7 run function wintertown_fx:sand/phase
execute if score @s wf_style matches 8 run function wintertown_fx:frost/phase
execute if score @s wf_style matches 9 run function wintertown_fx:hex/phase
