execute if score @s wt_frame matches 1 run particle end_rod ~ ~5 ~ 0.12 0.8 0.12 0 6 normal @a[distance=..48,tag=!wt_quiet]
execute if score @s wt_frame matches 2 run particle end_rod ~ ~3 ~ 0.12 0.8 0.12 0 6 normal @a[distance=..48,tag=!wt_quiet]
execute if score @s wt_frame matches 3 run particle end_rod ~ ~1 ~ 0.12 0.8 0.12 0 6 normal @a[distance=..48,tag=!wt_quiet]
kill @s[scores={wt_frame=3..}]
