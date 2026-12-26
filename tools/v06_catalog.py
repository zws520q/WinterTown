"""Build the 0.6 catalogue from a stopped Forge probe and installed JARs."""
from collections import Counter, defaultdict
import json
import re
import zipfile

import v06
from v05 import dump
from pack import read_json, require

ADDONS = {"ancient_aether", "aether_redux", "deep_aether", "lost_aether_content"}
COOK = "kaleidoscope_cookery"
KITCHEN = set("""stove pot stockpot stockpot_lid chopping_board kitchenware_racks kitchen_shelf
bamboo_tray shawarma_spit millstone steamer teapot empty_cup oil_pot enamel_basin fruit_basket
iron_kitchen_knife gold_kitchen_knife diamond_kitchen_knife netherite_kitchen_knife kitchen_shovel""".split())


def item_groups(records):
    groups = defaultdict(list)
    for r in records:
        if r["kind"] != "item":
            continue
        cls = r["java_class"].split(".")[-1]
        if r["id"].startswith(COOK + ":") and r["id"].split(":")[1] in KITCHEN:
            groups["kitchen"].append(r["id"])
        for group, pattern in (("accessory", "Ring|Pendant|Cape|Gloves|Accessory|MiscItem"),
                               ("equipment", "Armor|Helmet|Boots|Chestplate|Leggings|Shield"),
                               ("tool_weapon", "Sword|Pickaxe|Axe|HoeItem|Shovel|BowItem|Hammer|Knife|Lance")):
            if re.search(pattern, cls):
                groups[group].append(r["id"])
    return {k: dict(count=len(v), ids=sorted(v)) for k, v in groups.items()}


def resources(server, client):
    lang = {"zh_cn": {}, "en_us": {}}
    sources = {}
    bosses = set()
    recipes = defaultdict(list)
    vanilla = next((server / "libraries/net/minecraft/server").rglob("*-extra.jar"))
    for jar in [vanilla, *sorted((server / "mods").glob("*.jar"))]:
        with zipfile.ZipFile(jar) as z:
            for path in z.namelist():
                m = re.fullmatch(r"assets/[^/]+/lang/(zh_cn|en_us).json", path)
                if m:
                    try:
                        lang[m[1]].update(json.loads(z.read(path).decode("utf-8-sig")))
                    except ValueError:
                        print("Invalid locale", jar.name, path)
                if path == "data/forge/tags/entity_types/bosses.json":
                    for val in json.loads(z.read(path))["values"]:
                        bosses.add(val if isinstance(val, str) else val["id"])
                m = re.fullmatch(r"data/([^/]+)/worldgen/(structure|structure_set)/(.+)\.json", path)
                if m:
                    sources[(m[2], m[1]+":"+m[3])] = jar.name + "!/" + path
                m = re.fullmatch(r"data/([^/]+)/recipes/(.+)\.json", path)
                if m:
                    recipes[m[1]+":"+m[2]].append((jar.name, path))
    for pack in read_json(client / "audit.json")["enabled"]:
        if not pack.startswith("file/"):
            continue
        folder = client / "resourcepacks" / pack[5:]
        for code in lang:
            for path in folder.glob(f"assets/*/lang/{code}.json"):
                lang[code].update(read_json(path))
    return lang, sources, bosses, recipes


def build(server, client, out):
    lang, sources, bosses, recipes = resources(server, client)
    def named(key, translation, **more):
        return dict(id=key, key=translation, zh_cn=lang["zh_cn"].get(translation),
                    en_us=lang["en_us"].get(translation), **more)

    world = defaultdict(list)
    for line in (server / "world.tsv").read_text("utf8").splitlines():
        kind, *fields = line.split("\t")
        world[kind].append(fields)
    rows = defaultdict(list)
    entities = set()
    for line in (server / "registry.tsv").read_text("utf8").splitlines():
        kind, key, *rest = line.split("\t")
        ns = key.split(":")[0]
        if ns not in ADDONS | {COOK}:
            continue
        rec = named(key, rest[0], kind=kind)
        if kind == "item":
            rec.update(use=rest[1], nutrition=None if rest[2] == "-" else int(rest[2]),
                       carrot=rest[4] == "true", java_class=rest[5])
            if rec["nutrition"] is not None:
                rows[ns+"_food"].append(rec)
        rows[ns].append(rec)
    for kind in ["entity", "biome", "dimension", "structure"]:
        for key, *_ in world[kind]:
            ns = key.split(":")[0]
            if kind == "entity":
                entities.add(key)
            if ns in ADDONS | {COOK}:
                rec = named(key, kind+"."+key.replace(":", ".").replace("/", "."), kind=kind)
                if kind == "entity":
                    rec["boss_tag"] = key in bosses
                if kind == "biome":
                    rec["dimensions"] = [d for d, ids in world["dimension"] if key in ids.split(",")]
                rows[ns].append(rec)
    archives = {m["id"]: zipfile.ZipFile(server / "mods" / m["filename"])
                for m in read_json(v06.LOCK)["mods"] if m["id"] in ADDONS | {COOK}}
    for key in (server / "runtime-advancements.txt").read_text("utf8").splitlines():
        ns, path = key.split(":")
        if ns in ADDONS | {COOK}:
            translation = None
            z = archives[ns]
            name = f"data/{ns}/advancements/{path}.json"
            if name in z.NameToInfo:
                title = json.loads(z.read(name)).get("display", {}).get("title")
                if isinstance(title, dict):
                    translation = title.get("translate")
            rows[ns].append(named(key, translation, kind="advancement"))
    for archive in archives.values():
        archive.close()
    menus, collisions, signatures = [], [], defaultdict(list)
    for key, typ, result, count, inputs in world["recipe"]:
        if typ == "null" and len(recipes[key]) == 1:
            jar, path = recipes[key][0]
            with zipfile.ZipFile(server / "mods" / jar) as z:
                typ = json.loads(z.read(path)).get("type", "unknown")
        if key.startswith(COOK+":") or result.startswith(COOK+":"):
            menu = dict(id=key, type=typ, result=result, count=int(count), ingredients=inputs.split(","),
                        files=recipes[key])
            namespace, path = key.split(":", 1)
            override = server / v06.COMPAT / "data" / namespace / "recipes" / (path + ".json")
            if override.is_file():
                menu.update(override=override.relative_to(server).as_posix(), effective_recipe=read_json(override))
            menus.append(menu)
        if inputs.strip(",") and typ not in ("null", "unknown"):
            signatures[typ, inputs].append((key, result))
    for (typ, pattern), matches in signatures.items():
        if len(matches) > 1 and any(k.startswith(COOK+":") for k, _ in matches):
            collisions.append(dict(type=typ, ingredients=pattern, recipes=matches))
    overwrites = {k: v for k, v in recipes.items() if len(v) > 1 and any(COOK.replace("_","") in j for j,p in v)}
    groups = {ns: dict(counts=dict(Counter(r["kind"] for r in rows[ns])), records=rows[ns],
                       item_groups=item_groups(rows[ns]),
                       food=rows[ns+"_food"]) for ns in sorted(ADDONS | {COOK})}
    sets, placements, dims = defaultdict(list), defaultdict(set), {}
    for sid, key, weight, placement in world["set"]:
        sets[key].append(dict(id=sid, weight=int(weight), placement=placement,
                              file=sources.get(("structure_set", sid))))
    for dim, key in world["placement"]:
        placements[key].add(dim)
    for dim, ids in world["dimension"]:
        dims[dim] = set(ids.split(","))
    allowed = {k:(ok=="true", d.split(",") if d else []) for k,ok,d in world["compass"]}
    structs = {}
    for key, ids in world["structure"]:
        translation = "structure."+key.replace(":", ".").replace("/", ".")
        pretty = " ".join(s[:1].upper()+s[1:] for s in key.split(":")[1].split("_"))
        intersect = {d:sorted(b & set(ids.split(","))) for d,b in dims.items() if b & set(ids.split(","))}
        can, listed = allowed.get(key, (None, []))
        supported = sorted(set(listed) & placements[key] & intersect.keys())
        data = named(key, translation, sets=sets[key], placement_dimensions=sorted(placements[key]),
                     biomes_by_dimension=intersect, compass_dimensions=listed, allowed=can,
                     dimensions=supported, source=sources.get(("structure", key)))
        data["keyword"] = (data["zh_cn"] or data["en_us"] or pretty) if can and supported else None
        structs[key] = data
    for collision in collisions:
        collision["status"] = "需核查自定义匹配"
        if collision["type"] == "minecraft:crafting":
            grids = []
            for recipe, _ in collision["recipes"]:
                [(jar, path)] = recipes[recipe]
                with zipfile.ZipFile(server / "mods" / jar) as z:
                    raw = json.loads(z.read(path))
                require(raw["type"] == "minecraft:crafting_shaped", path)
                grids.append([[raw["key"].get(k) for k in line] for line in raw["pattern"]])
            if all(grid == grids[0] for grid in grids):
                collision.update(status="已核实同格同料，产物竞争，未测客户端选择", grid=grids[0])
    boss_ids = sorted(k for k in bosses & entities if k.split(":")[0] in ADDONS)
    report = dict(mods=groups, source=read_json(v06.LOCK)["mods"], dimensions=sorted(dims),
                  excluded={"MuoniumPlayer 3.0.0 CI": "未证实与正式发布工件等价",
                            "Deep Aether 1.1.7": "下载不完整", "Lost Content 1.2.3": "下载不完整",
                            "Redux 2.0.18": "试装，最终采用 2.0.19"},
                  grouping="厨具按实装清单，装备、饰品与工具按物品实现类辅助分组，非完整槽位判定。完整记录见 records。Boss 按实装实体与 JAR 的 Forge 标签交集，龙卷分段不单算。",
                  bosses=[k for k in boss_ids if k != "deep_aether:eots_segment"],
                  boss_entities=boss_ids,
                  dungeons=[v for k,v in structs.items() if k.split(":")[0] in ADDONS and k.endswith("_dungeon")],
                  cookery_recipes=menus, matching_inputs=collisions, duplicate_recipe_files=overwrites,
                  limits="null 表示无匹配翻译或无法确认。营养取实装默认物品栈。自定义配方类型缺失时补取同 ID 唯一 JAR 配方的类型。相同输入仅为候选，未覆盖自定义匹配、NBT、配方优先级。",
                  registry_counts={k:len(v) for k,v in world.items()})
    dump(out / "v06_catalog.json", report)
    dump(out / "evidence/structures.json", structs)
    dump(out / "evidence/entities.json", sorted(entities))
    print({k:v["counts"] for k,v in groups.items()})
    print("Boss entities",report["boss_entities"],"dungeons",len(report["dungeons"]))
    print("Cookery food",len(groups[COOK]["food"]),"recipes",len(menus),
          "matching inputs",len(collisions),"duplicate IDs",len(overwrites))
    return structs, entities


if __name__ == "__main__":
    build(v06.GATE / "s7", v06.GATE / "client", v06.GATE)
