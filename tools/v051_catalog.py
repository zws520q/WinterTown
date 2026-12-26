"""Export the gated runtime and the corresponding installed Chinese language resources."""
from collections import Counter
import hashlib
import json
import re
import zipfile

import v051
import v051_gate
import v051_schematics
from pack import read_json, require
from quest_policy import LIFE
from v05 import dump

CORE = {
    "动力与传动": """water_wheel large_water_wheel shaft cogwheel large_cogwheel gearbox vertical_gearbox
        encased_chain_drive adjustable_chain_gearshift clutch gearshift rotation_speed_controller
        windmill_bearing sail_frame white_sail speedometer stressometer hand_crank steam_engine
        flywheel blaze_burner fluid_tank mechanical_pump fluid_pipe smart_fluid_pipe fluid_valve""",
    "加工": """millstone crushing_wheel mechanical_press mechanical_mixer basin depot encased_fan
        mechanical_saw mechanical_drill deployer mechanical_crafter spout item_drain mechanical_arm
        mechanical_harvester mechanical_plough mechanical_roller""",
    "仓储与物流": """belt_connector chute smart_chute andesite_funnel brass_funnel andesite_tunnel
        brass_tunnel item_vault stockpile_switch content_observer filter attribute_filter
        packager repackager stock_link stock_ticker package_frogport chain_conveyor factory_gauge
        redstone_link display_link display_board""",
    "移动结构与列车": """mechanical_bearing clockwork_bearing cart_assembler portable_storage_interface
        portable_fluid_interface linear_chassis radial_chassis super_glue gantry_shaft gantry_carriage
        mechanical_piston sticky_mechanical_piston piston_extension_pole rope_pulley hose_pulley
        controls track track_station track_signal track_observer schedule""",
    "蓝图与工具": """schematic_table schematicannon schematic_and_quill empty_schematic schematic wrench goggles
        andesite_casing brass_casing copper_casing andesite_alloy precision_mechanism""",
}
CORE_IDS = {"create:" + k: group for group, names in CORE.items() for k in names.split()}
KITCHEN = {"herbalbrews:" + key for key in "stove tea_kettle copper_tea_kettle cauldron jug".split()}


def translations(server, client, mods):
    lang, sources, original, fish = {}, {}, {}, set()
    names = {m["filename"] for m in mods}
    for jar in sorted((server / "mods").glob("*.jar")):
        with zipfile.ZipFile(jar) as z:
            for entry in z.namelist():
                if entry == "data/minecraft/tags/items/fishes.json" and jar.name in names:
                    fish.update(x for x in json.loads(z.read(entry))["values"] if isinstance(x, str))
                if not re.fullmatch(r"assets/[^/]+/lang/zh_cn\.json", entry):
                    continue
                data = json.loads(z.read(entry).decode("utf-8-sig"))
                source = jar.name + "!" + entry
                if jar.name in names:
                    original[source] = data
                lang.update(data)
                sources.update(dict.fromkeys(data, source))
    for path in sorted((client / "resourcepacks/WinterTown-ZH/assets").glob("*/lang/zh_cn.json")):
        data = read_json(path)
        lang.update(data)
        sources.update(dict.fromkeys(data, path.relative_to(client).as_posix()))
    return lang, sources, original, fish


def build(server, client):
    v051_gate.audit(server)
    report = v051_schematics.check(server)
    hashes = {}
    for side, dest in [("client", client), ("server", server)]:
        hashes[side] = v051.audit(side, dest)["sha512"]
        require(hashes[side] == read_json(dest / "sha512.json"), side)
    mods = read_json(v051.LOCK)["mods"]
    spaces = {ns for m in mods for ns in m["providers"]}
    lang, sources, original, fish = translations(server, client, mods)
    suggestions = read_json(v051.BASE / "catalog_labels.json")
    config, records, items, counts = {}, [], set(), Counter()
    raw = (server / "registry.tsv").read_bytes()
    fish.update(line.split("\t")[1].removesuffix("_bucket") for line in raw.decode().splitlines()
                if line.startswith("item\taquaculture:") and line.endswith(".AquaFishBucket"))
    for line in raw.decode().splitlines():
        kind, key, label, *details = line.split("\t")
        if kind == "config":
            config[key] = label
            continue
        ns = key.split(":")[0]
        groups = []
        row = dict(id=key, kind=kind, key=label, zh_cn=lang.get(label),
                   source=sources.get(label), categories=groups)
        if not row["zh_cn"]:
            if ns == "herbalbrews":
                stem = key.partition(":")[2].removesuffix("_block")
                for prefix in ("item", "block"):
                    alias = f"{prefix}.{ns}.{stem}"
                    if alias in lang:
                        row.update(alias_key=alias, reference=lang[alias], source=sources[alias])
                        break
            if "reference" not in row:
                row["reference"] = suggestions.get(re.sub(r"(fish_roll_medley)_\d+$", r"\1", key))
        if ns in spaces:
            groups.append("新增模组")
            counts[ns + "/" + kind] += 1
        if key in KITCHEN or key.endswith("_knife") and ns in spaces:
            groups.append("厨具")
        if key in CORE_IDS:
            groups.append(CORE_IDS[key])
        if kind == "item":
            items.add(key)
            anim, value, base, counted, cls = details
            row.update(animation=anim, nutrition=None if value == "-" else int(value),
                       base_nutrition=None if base == "-" else int(base),
                       counts=counted == "true", item_class=cls)
            if key in fish or cls.endswith(".FishItem") or key in {"aquaculture:goldfish",
                                                                    "aquaculture:jellyfish"}:
                groups.append("鱼获")
            if cls.endswith(".AquaFishBucket"):
                groups.append("水产桶")
            if anim == "DRINK" and ns == "herbalbrews" and value != "-":
                groups.append("茶饮与咖啡")
            if value != "-" or base != "-":
                groups.append("饮品" if anim == "DRINK" else "食物")
            elif anim in ("EAT", "DRINK"):
                groups.append("仅有使用动作，能否食用待核")
        if groups:
            records.append(row)
    require(set(CORE_IDS) <= items, str(set(CORE_IDS) - items))
    require(all(set(row) <= items for row in LIFE["l02"].values()), "Unregistered grant")
    require(sum("茶饮与咖啡" in r["categories"] and r["counts"] for r in records) == 9, "Tea")
    require(sum(r.get("counts", False) for r in records) >= 135, "Milestone pool")
    records.sort(key=lambda r: (r["id"], r["kind"]))
    summary = {m["id"]: {kind: sum(counts[ns + "/" + kind] for ns in m["providers"])
                          for kind in ("item", "block")} for m in mods}
    return dict(version="0.5.2", source=f"{server.name}/registry.tsv", registry_sha512=hashlib.sha512(raw).hexdigest(),
                jars=hashes, registered_items=len(items), added=summary, config=config,
                categories=dict(Counter(g for r in records for g in r["categories"])),
                counted=sum(bool(r.get("counts")) for r in records), schematics=report,
                missing=sum(not r["zh_cn"] for r in records), records=records, languages=original)


def cell(text):
    return str(text).replace("|", r"\|").replace("\n", " ")


def markdown(data):
    lines = ["# 冬日小镇生活与机械图鉴", "",
             f"版本 {data['version']}。已遍历 {data['registered_items']} 个实装注册物品，"
             f"胡萝卜版判定 {data['counted']} 项可计入。{data['missing']} 条未找到对应简中名。",
             "物品和方块分列。营养按默认物品栈读取，单位为半格鸡腿。计心直接调用模组判定。",
             "仅有进食或饮用动作的条目包括药水和工具，单独标为待核。特殊标签、玩家状态、"
             "交互式整盘料理、实际可获得性和食用效果仍需实测。译名取自服务端同版模组与客户端汉化包。",
             "标有“异键”的名称取自同包另一语言键。“参考”是图鉴暂译，两者均缺少直接匹配的简中键，"
             "不代表游戏内显示。水产乐事本版没有内置简中，原版客户端语言资产未参与提取。",
             "", "|新增模组|物品|方块|", "|---|---:|---:|"]
    for key, counts in data["added"].items():
        lines.append(f"|{key}|{counts['item']}|{counts['block']}|")
    for group, count in data["categories"].items():
        lines.extend(["", f"## {group} · {count}", "", "|中文名|类型|注册名|语言键|营养|计心|",
                      "|---|---|---|---|---:|---|"])
        for row in data["records"]:
            if group not in row["categories"]:
                continue
            kind = "物品" if row["kind"] == "item" else "方块"
            n = row.get("nutrition")
            counted = "—" if kind == "方块" else ("是" if row["counts"] else "否")
            name = row["zh_cn"] or (row.get("reference") or "缺译") + (
                "〔异键〕" if "alias_key" in row else "〔参考〕")
            key = row["key"] + (" → " + row["alias_key"] if "alias_key" in row else "")
            lines.append(f"|{cell(name)}|{kind}|{row['id']}|{key}|"
                         f"{n if n is not None else '—'}|{counted}|")
    for source, entries in data["languages"].items():
        lines.extend(["", "## " + source, "", "|原始键|简中值|", "|---|---|"])
        lines.extend(f"|{cell(k)}|{cell(v)}|" for k, v in sorted(entries.items()))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    out = v051.isolated(v051.GATE / "catalog")
    data = build(v051.isolated(v051.GATE / "s6"), v051.isolated(v051_gate.CLIENT))
    dump(out / "catalog.json", data)
    (out / "catalog.md").write_text(markdown(data), "utf8")
    print(data["added"], data["categories"], data["missing"], data["counted"])
