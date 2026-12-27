"""WinterTown Create structures. Local east +X, up +Y, south +Z."""
import v051_layouts as old


def pillar(b, x, top, z):
    for y in range(1, top + 1):
        b(x, y, z, "andesite_casing")


def belt(b, start, end, z):
    for x in range(start, end + 1):
        b(x, 1, z, "belt", facing="east", part={start: "start", end: "end"}.get(x, "middle"))
    b(start, 1, z-1, "shaft", axis="z")
    b(end, 2, z, "brass_belt_funnel", facing="west", shape="retracted")


def split(b, x, z, target="storagedrawers:oak_full_drawers_1", **props):
    b(x, 2, z, "brass_belt_funnel", facing="north", shape="pulling")
    b(x, 2, z+1, target, **props)
    pillar(b, x, 1, z+1)


def wash(b, x, z, smoke=False):
    b(x, 2, z-2, "encased_fan", facing="south")
    if smoke:
        b(x, 2, z-1, "minecraft:campfire")
    else:
        b(x, 2, z-1, "minecraft:oak_leaves", persistent="true")
    for k in (1, 2):
        pillar(b, x, 1, z-k)


def output(b, x, z):
    b(x, 2, z, "minecraft:barrel", facing="up")
    pillar(b, x, 1, z)


def tower():
    b = old.tower()
    pillar(b, 3, 2, 5)
    return b


def workshop():
    b = old.workshop()
    for x in (2, 5):
        pillar(b, x, 2, 2)
    b(7, 1, 5, "andesite_casing")
    b(7, 2, 5, "mechanical_saw", facing="up", axis_along_first="true")
    b(8, 2, 5, "shaft", axis="x")
    return b


def iron():
    b = old.iron()
    b.cells[3, 2, 4] = ("create:smart_chute", dict(powered="false"))
    pillar(b, 6, 1, 2)
    pillar(b, 8, 1, 5)
    pillar(b, 4, 4, 0)
    for x in (2, 5):
        b(x, 6, 3, "minecraft:glass")
    b(3, 6, 6, "minecraft:glass")
    pillar(b, 3, 5, 6)
    pillar(b, 10, 2, 6)
    b(10, 3, 6, "shaft", axis="x")
    b.cells[11, 3, 6][1].update(facing="east")
    return b


def bakery():
    # Raise the field for a continuous second seed separator, wash and smoke line.
    b = old.Layout("04_wheat_flour_bakery", 23, 11)
    for (x, y, z), (key, props) in old.wheat().cells.items():
        if not y or z in (1, 9) and x >= 11:
            continue
        b(x, y+2, z, key, **props)
    for x, z in ((0, 5), (5, 5), (12, 6)):
        pillar(b, x, 2, z)
    b(11, 2, 5, "smart_chute", powered="false")
    belt(b, 11, 21, 5)
    split(b, 13, 5)
    wash(b, 15, 5)
    wash(b, 18, 5, True)
    output(b, 22, 5)
    # Support farmland from the outer rim without blocking the radial shaft or dust.
    for x, z in ((1, 4), (9, 6), (4, 1), (6, 9)):
        pillar(b, x, 4, z)
    for x in (2, 8):
        for z in (4, 6):
            b(x, 4, z, "minecraft:stone")
            b.cells[x, 5, z] = ("minecraft:stone_slab", dict(waterlogged="true"))
    return b


def forest():
    b = old.Layout("05_tree_charcoal_farm", 24, 15, {(x, 7) for x in range(8)})
    for x, z in ((3, 7), (7, 3), (11, 7), (7, 11)):
        b(x, 1, z, "minecraft:dirt")
    for x in range(7):
        b(x, 0, 7, "shaft", axis="x")
    b(7, 0, 7, "gearbox", axis="z")
    b(7, 1, 7, "shaft")
    b(7, 2, 7, "mechanical_bearing", facing="up")
    for x in range(7, 11):
        b(x, 3, 7, "andesite_casing")
    b(10, 2, 7, "andesite_casing")
    b(11, 2, 7, "mechanical_saw", facing="north")
    b(10, 4, 7, "minecraft:barrel")
    b(10, 4, 8, "andesite_casing")
    b(11, 4, 8, "deployer", facing="down")
    b(11, 4, 7, "andesite_casing")
    b(11, 5, 7, "andesite_casing")
    b(12, 5, 7, "portable_storage_interface", facing="east")
    b(14, 5, 7, "portable_storage_interface", facing="west")
    b(14, 4, 7, "smart_chute", powered="false")
    b(14, 3, 7, "minecraft:barrel")
    b(14, 2, 7, "smart_chute", powered="false")
    b(14, 3, 8, "brass_funnel", facing="south", extracting="true")
    b(14, 2, 8, "minecraft:hopper", facing="down")
    b(14, 1, 8, "minecraft:barrel")
    belt(b, 14, 22, 7)
    b(18, 2, 9, "encased_fan", facing="north")
    b(18, 2, 8, "blaze_burner", blaze="smouldering")
    b(20, 2, 8, "deployer", facing="west", axis_along_first="false")
    b(20, 2, 9, "shaft", axis="z")
    for x, z in ((18, 9), (18, 8), (20, 8)):
        pillar(b, x, 1, z)
    split(b, 21, 7, "minecraft:hopper", facing="west")
    output(b, 23, 7)
    return b


def alloy():
    b = old.Layout("06_andesite_alloy_line", 14, 8)
    b(1, 4, 4, "minecraft:barrel", facing="up")
    b(1, 3, 4, "millstone")
    b(2, 3, 4, "cogwheel")
    b(1, 2, 4, "smart_chute", powered="false")
    belt(b, 1, 9, 4)
    wash(b, 5, 4)
    split(b, 7, 4)
    b(10, 2, 4, "minecraft:hopper", facing="east")
    b(11, 2, 3, "minecraft:hopper", facing="south")
    b(11, 3, 3, "minecraft:barrel", facing="up")
    for x, z in ((10, 4), (11, 3), (11, 4)):
        pillar(b, x, 1, z)
    b(11, 2, 4, "basin", facing="east")
    b(12, 1, 4, "minecraft:barrel", facing="up")
    b(11, 4, 4, "mechanical_mixer")
    b(11, 4, 5, "cogwheel")
    b(11, 4, 6, "cogwheel")
    pillar(b, 11, 3, 6)
    return b


def heavy():
    b = old.Layout("07_crushing_crafter_station", 12, 8)
    for x in (1, 3):
        b(x, 3, 3, "crushing_wheel", axis="z")
    b(1, 3, 4, "shaft", axis="z")
    for x in (1, 2):
        b(x, 3, 5, "encased_chain_drive", axis="z", part="start" if x == 1 else "end")
        pillar(b, x, 2, 5)
        b(x+1, 3, 4, "cogwheel", axis="z")
    b(2, 4, 3, "minecraft:hopper", facing="down")
    b(2, 5, 3, "minecraft:barrel", facing="up")
    pillar(b, 2, 3, 2)
    b(2, 4, 2, "andesite_casing")
    b(2, 2, 3, "chute")
    b(2, 1, 3, "minecraft:barrel")
    for x in range(7, 10):
        for y in range(2, 5):
            b(x, y, 3, "mechanical_crafter", facing="south",
              pointing="down" if y > 2 or x == 8 else ("right" if x == 7 else "left"))
    b(8, 1, 3, "minecraft:barrel")
    b(6, 3, 3, "cogwheel", axis="z")
    b(6, 3, 2, "shaft", axis="z")
    pillar(b, 6, 2, 2)
    return b


def foundry():
    b = old.Layout("08_brass_blaze_foundry", 21, 9)
    b(3, 1, 2, "blaze_burner", blaze="smouldering")
    b(3, 2, 2, "basin", facing="south")
    b(3, 1, 3, "minecraft:barrel", facing="south")
    b(3, 4, 2, "mechanical_mixer")
    b(3, 4, 1, "cogwheel")
    # Carry the gear on the west jamb and lintel, clear of the north fuel port.
    pillar(b, 2, 3, 1)
    b(3, 3, 1, "andesite_casing")
    for x, face in ((2, "east"), (4, "west")):
        b(x, 2, 2, "minecraft:hopper", facing=face)
        b(x, 3, 2, "minecraft:barrel", facing="up")
        pillar(b, x, 1, 2)
    # Gold press followed by five complete triplets on a single belt.
    belt(b, 1, 19, 6)
    b(1, 2, 6, "smart_chute", powered="false")
    b(1, 3, 6, "minecraft:barrel", facing="up")
    b(2, 3, 6, "mechanical_press", facing="east")
    for x in range(3, 18):
        b(x, 3, 6, "deployer", facing="down", axis_along_first="true")
        b(x, 4, 6, "minecraft:hopper", facing="down")
        b(x, 5, 6, "minecraft:barrel", facing="up")
    b(18, 3, 6, "shaft", axis="x")
    pillar(b, 18, 2, 5)
    b(18, 3, 5, "andesite_casing")
    output(b, 20, 6)
    return b


def vault():
    b = old.Layout("10_vault_stock_center", 13, 10)
    for x in range(2, 11):
        for y in range(1, 4):
            for z in range(5, 8):
                b(x, y, z, "item_vault", axis="x", large="true")
    b(3, 1, 4, "packager", facing="north", linked="true")
    b(3, 2, 4, "package_frogport")
    b(4, 1, 4, "stock_link", face="wall", facing="east")
    for y in range(1, 5):
        b(3, y, 2, "shaft")
    b(3, 5, 2, "chain_conveyor")
    b(8, 1, 3, "stock_ticker")
    b(8, 1, 2, "brown_seat")
    b(10, 1, 2, "red_postbox")
    return b


def boiler(level):
    b = old.steam()
    for pos, (key, _) in list(b.cells.items()):
        if key == "minecraft:campfire":
            b.cells[pos] = ("create:blaze_burner", dict(blaze="smouldering"))
    if level == 4:
        for z in (2, 10):
            b(10, 3, z, "shaft", axis="x")
            pillar(b, 10, 2, z)
        return b

    b.name = "wt_12_steam_powerhouse_t9.nbt"
    # Third renewable branch rotated to the south. Leave a service hatch under the centre.
    for (x, y, z), (key, props) in list(b.cells.items()):
        if key in ("create:steam_engine", "create:fluid_tank") or (x in (9, 11) and y == 3):
            del b.cells[x, y, z]
        elif x <= 8 and y:
            rename = dict(east="north", west="south", north="west", south="east")
            rotated = {rename.get(k, k): rename.get(v, v) if k == "facing" else
                       ("z" if k == "axis" else v) for k, v in props.items()}
            b(z+4, y, 16-x, key, **rotated)
    for z in range(11, 17):
        for x in range(4, 14):
            b(x, 0, z, "minecraft:stone_bricks")
    del b.cells[10, 0, 6]
    for x in range(9, 12):
        for z in range(5, 8):
            if (x, 1, z) not in b.cells:
                b(x, 1, z, "blaze_burner", blaze="smouldering")
            for y in range(2, 6):
                b(x, y, z, "fluid_tank", bottom=str(y == 2).lower(), top=str(y == 5).lower())
        for y in range(3, 6):
            b(x, y, 4, "steam_engine", face="wall", facing="north")
            b(x, y, 2, "shaft", axis="x")
    for y in range(3, 6):
        b(12, y, 2, "cogwheel", axis="x")
    b(13, 4, 2, "shaft", axis="x")
    pillar(b, 10, 2, 2)
    return b


def layouts():
    result = [tower(), workshop(), iron(), bakery(), forest(), alloy(), heavy(), foundry(),
              old.depot(), vault(), boiler(4), boiler(9)]
    result[8].name = "wt_09_frogport_depot.nbt"
    result[10].name = "wt_11_steam_boiler_t4.nbt"
    for i, b in enumerate(result, 1):
        b.name = f"wt_c{i:02d}_" + b.name.split("_", 2)[2]
    return result
