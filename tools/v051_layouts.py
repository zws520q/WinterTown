"""Block coordinates in local +X east, +Z south, +Y up. No inventories or bound networks."""
from pack import require


class Layout:
    def __init__(self, name, width, depth, holes=()):
        self.name = "wt_" + name + ".nbt"
        self.cells = {}
        for x in range(width):
            for z in range(depth):
                if (x, z) not in holes:
                    self(x, 0, z, "minecraft:stone_bricks" if (x + z) % 2 else "minecraft:andesite")

    def __call__(self, x, y, z, block, **properties):
        pos = (x, y, z)
        require(pos not in self.cells and min(pos) >= 0, f"{self.name} collision {pos}")
        key = block if ":" in block else "create:" + block
        self.cells[pos] = (key, properties)

    def wire(self, x, y, z, *sides):
        self(x, y-1, z, "minecraft:stone")
        self(x, y, z, "minecraft:redstone_wire", **dict.fromkeys(sides, "side"))


def tower():
    b = Layout("01_waterwheel_tower", 7, 7)
    for z in (1, 2):
        b(3, 3, z, "large_water_wheel", axis="z", extension=str(z == 2).lower())
        for x in (0, 6):
            for y in range(1, 7):
                b(x, y, z, "minecraft:spruce_log")
    b(3, 3, 3, "gearbox", axis="x")
    for y in (4, 5):
        b(3, y, 3, "shaft")
    for i in (0, 1):
        b(3+i, 6+i, 3+i, "large_cogwheel")
        b(4+i, 6+i, 4+i, "cogwheel")
    b(4, 5, 4, "shaft")
    b(5, 8, 5, "shaft")
    for z in range(4, 7):
        b(3, 3, z, "shaft", axis="z")
    return b


def workshop():
    b = Layout("02_4in1_workshop", 9, 7)
    for x in (1, 4):
        b(x, 1, 2, "depot" if x == 1 else "basin")
        if x == 1:
            b(x, 3, 2, "mechanical_press", facing="east")
        else:
            b(x, 3, 2, "mechanical_mixer")
        b(x+1, 3, 2, "shaft" if x == 1 else "cogwheel", axis="x" if x == 1 else "y")
    b(7, 2, 2, "millstone")
    b(7, 1, 2, "gearbox", axis="z")
    b(8, 1, 2, "shaft", axis="x")
    for z in (4, 6):
        b(0, 2, z, "clutch", axis="x")
        b(0, 3, z, "minecraft:lever", face="floor")
        b(1, 2, z, "encased_fan", facing="east")
        if z == 4:
            b(2, 2, z, "minecraft:oak_leaves", persistent="true")
        else:
            b(2, 2, z, "minecraft:campfire")
        b(4, 1, z, "depot")
        for x in (0, 1, 2):
            b(x, 1, z, "andesite_casing")
    return b


def iron():
    b = Layout("03_cobble_iron_mill", 12, 7)
    for x in (3, 4):
        b(x, 5, 2, "cogwheel", axis="z")
        b(x, 5, 3, "mechanical_drill", facing="south")
        b(x, 4, 4, "minecraft:hopper", facing="down" if x == 3 else "west")
        for z in (3, 5):
            b(x, 6, z, "minecraft:glass")
        b(x, 5, 5, "minecraft:glass")
    for x in (2, 5):
        b(x, 6, 4, "minecraft:glass")
        b(x, 5, 4, "minecraft:oak_leaves", persistent="true")
    b(4, 5, 1, "clutch", axis="z")
    b(4, 5, 0, "shaft", axis="z")
    b(3, 3, 4, "millstone")
    b(2, 3, 4, "cogwheel")
    b(3, 2, 4, "chute")
    for x in range(3, 10):
        b(x, 1, 4, "belt", facing="east", part={3: "start", 9: "end"}.get(x, "middle"))
    b(3, 1, 3, "shaft", axis="z")
    b(6, 2, 2, "encased_fan", facing="south")
    b(6, 2, 3, "minecraft:oak_leaves", persistent="true")
    b(8, 2, 5, "brass_funnel", facing="north")
    b(8, 2, 6, "storagedrawers:oak_full_drawers_1")
    b(9, 2, 4, "brass_funnel", facing="west")
    b(10, 2, 4, "minecraft:barrel")
    b(10, 1, 3, "minecraft:stone")
    b(10, 2, 3, "minecraft:comparator", facing="south")
    b.wire(10, 2, 2, "north", "south")
    b.wire(10, 2, 1, "south", "west")
    for x in range(9, 4, -1):
        b.wire(x, min(5, 12-x), 1, "east", "west")
    b(10, 1, 4, "andesite_casing")
    b(11, 1, 6, "basin")
    b(11, 3, 6, "mechanical_press")
    return b


def wheat():
    b = Layout("04_wheat_flour_bakery", 15, 11, {(11, 5), (12, 5)})
    for x in range(1, 10):
        for z in range(1, 10):
            d = (x-5)**2 + (z-5)**2
            if 0 < d <= 21:
                b(x, 3, z, "minecraft:farmland", moisture="7")
    b(5, 1, 5, "gearbox", axis="z")
    for x in range(5):
        b(x, 1, 5, "shaft", axis="x")
    b(5, 2, 5, "clutch")
    b(5, 3, 5, "mechanical_bearing", facing="up")
    b(5, 4, 5, "andesite_casing")
    for x in range(6, 10):
        b(x, 4, 5, "linear_chassis", axis="x")
        b(x, 4, 4, "mechanical_harvester", facing="north")
    b(8, 5, 5, "minecraft:barrel")
    b(9, 5, 5, "portable_storage_interface", facing="east")
    b(11, 5, 5, "portable_storage_interface", facing="west")
    b(11, 4, 5, "chute")
    b(11, 3, 5, "minecraft:barrel")
    b(11, 2, 5, "smart_chute", powered="false")
    b(11, 1, 5, "millstone")
    b(11, 1, 4, "cogwheel")
    b(11, 0, 5, "minecraft:hopper", facing="east")
    b(12, 0, 5, "minecraft:barrel", facing="up")
    b(11, 3, 6, "brass_funnel", facing="south", extracting="true")
    b(11, 2, 6, "minecraft:hopper", facing="east")
    b(12, 2, 6, "storagedrawers:oak_full_drawers_1")
    b(10, 2, 5, "minecraft:stone")
    b(10, 3, 5, "minecraft:comparator", facing="east")
    b.wire(10, 3, 4, "south", "north")
    b.wire(10, 2, 3, "south", "west")
    for x in range(5, 10):
        b.wire(x, 2, 3, "east", "south" if x == 5 else "west")
    b.wire(5, 2, 4, "north", "south")
    for z in (1, 9):
        b(11, 2, z, "encased_fan", facing="east")
        if z == 1:
            b(12, 2, z, "minecraft:oak_leaves", persistent="true")
        else:
            b(12, 2, z, "minecraft:campfire")
        b(13, 1, z, "depot")
    return b


def depot():
    b = Layout("05_frogport_depot", 9, 7, {(6, z) for z in range(3, 7)})
    for x in (1, 6):
        for dx in (0, 1):
            b(x+dx, 2, 3, "item_vault")
        b(x, 2, 2, "packager")
        b(x, 3, 2, "package_frogport")
        b(x, 3, 3, "stock_link")
        b(x, 5, 1, "chain_conveyor")
        for y in range(1, 5):
            b(x, y, 1, "shaft")
    b(4, 1, 2, "stock_ticker")
    b(4, 1, 3, "brown_seat")
    b(6, 1, 3, "smart_chute", powered="false")
    b(6, 0, 3, "minecraft:hopper", facing="south")
    b(6, 0, 4, "minecraft:hopper", facing="south")
    b(6, 0, 5, "minecraft:hopper", facing="south")
    b(6, 0, 6, "storagedrawers:controller")
    b(6, 1, 6, "storagedrawers:oak_full_drawers_2")
    for x in (5, 7):
        b(x, 1, 6, "storagedrawers:oak_full_drawers_2")
    return b


def steam():
    b = Layout("06_starter_steam_boiler", 11, 9)
    for x in (5, 6, 7):
        for z in (3, 4, 5):
            if x != 6 and z != 4:
                b(x, 1, z, "minecraft:campfire")
            for y in (2, 3):
                b(x, y, z, "fluid_tank", bottom=str(y == 2).lower(), top=str(y == 3).lower())
    for x in (5, 7):
        for z, face, shaft in ((2, "north", 0), (6, "south", 8)):
            b(x, 3, z, "steam_engine", face="wall", facing=face)
            b(x, 3, shaft, "shaft", axis="x")
    b(3, 2, 4, "mechanical_pump", facing="east")
    b(3, 3, 3, "large_cogwheel", axis="x")
    b(2, 3, 3, "cogwheel", axis="x")
    b(2, 4, 2, "large_cogwheel", axis="x")
    b(1, 4, 2, "shaft", axis="x")
    b(0, 4, 2, "water_wheel", facing="west")
    for x in (1, 2, 4):
        b(x, 2, 4, "fluid_pipe", north="false", south="false", up="false",
          west=str(x != 1).lower(), down=str(x == 1).lower())
    return b


def layouts():
    return [fn() for fn in (tower, workshop, iron, wheat, depot, steam)]
