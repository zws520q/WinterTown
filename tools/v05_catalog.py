"""Cross-reference the saved Forge registry, JAR resources and active Paxi overlay."""
import json
import re
import zipfile

from extract_catalog import registry, walk
from pack import read_json, require
from v05 import GATE, PACK, dump, isolated, verify_folder

N = "wintertown_adventure"
TABLE = re.compile(r"data/([^/]+)/loot_tables/(.+)\.json")


def table(source, key, raw):
    ns, name = TABLE.fullmatch(key).groups()
    return {"id": f"{ns}:{name}", "source": source + "!" + key,
            "items": sorted({e["name"] for e in walk(json.loads(raw))
                             if e.get("type") in ("minecraft:item", "item") and "name" in e})}


def export(server):
    process = read_json(server / "process.json")
    log = (server / "console.log").read_text("utf8", errors="replace")
    require(process.get("done") and process["exit"] == 0 and process["sent"][-1] == "stop"
            and "All dimensions are saved" in log and "wintertown_adventure (paxi)" in log,
            "Cold start, Paxi or stop not proven")
    folder = server / "mods"
    check = verify_folder("server", folder)
    require(check["sha512"] == read_json(server / "sha512.json"), "Drift after startup")
    reg = registry(server / "WinterTownTrial/level.dat")
    overlay = server / "config/paxi/datapacks" / PACK.name
    data = overlay / "data" / N
    bosses = read_json(data / "tags/entity_types/bosses.json")["values"]
    require(len(set(bosses)) == 30 and set(bosses) <= reg["entity_type"], "Boss registry")
    owners = {ns: file for ns, file in check["providers"].items()
              if ns in {"goety", "cataclysm", "twilightforest", "paxi", "lionfishapi"}
              or (file.lower().startswith("yungs") and "!" not in file)}
    languages, tables, missing, models = {}, [], [], set()
    for jar in sorted(set(owners.values())):
        with zipfile.ZipFile(folder / jar) as z:
            found = False
            for key in z.namelist():
                if TABLE.fullmatch(key):
                    tables.append(table(jar, key, z.read(key)))
                if key.endswith("/lang/zh_cn.json"):
                    languages[jar + "!" + key] = json.loads(z.read(key).decode("utf-8-sig"))
                    found = True
                m = re.fullmatch(r"assets/([^/]+)/models/item/(.+)\.json", key)
                if m:
                    models.add(":".join(m.groups()))
            if not found:
                missing.append(jar)
    zh = {k: v for values in languages.values() for k, v in values.items()}
    records = {}
    for kind in ("item", "entity_type"):
        rows = []
        for key in sorted(reg[kind]):
            ns, name = key.split(":")
            if ns not in owners and key not in bosses:
                continue
            keys = ["entity." + ns + "." + name] if kind == "entity_type" else [
                prefix + ns + "." + name for prefix in ("item.", "block.")]
            lang_key = next((k for k in keys if k in zh), None)
            rows.append(dict(id=key, jar=check["providers"][ns], lang_key=lang_key,
                             zh=zh.get(lang_key), boss=key in bosses if kind == "entity_type" else False))
        records[kind] = rows
    paths = sorted(overlay.rglob("*"))
    for p in paths:
        key = p.relative_to(overlay).as_posix()
        if TABLE.fullmatch(key):
            row = table(PACK.name, key, p.read_bytes())
            if key.startswith(f"data/{N}/"):
                require(set(row["items"]) <= reg["item"], key)
            tables.append(row)
    fallback = dict(entity="minecraft:wither_skeleton", tag="wt_echo",
                    advancement=N + ":twilight_crown", chest=N + ":chests/twilight_crown_reward",
                    item="minecraft:golden_helmet", nbt="WinterTownCrown:1b")
    report = dict(server=str(server), registry="WinterTownTrial/level.dat", sources=owners,
                  hashes={p: check["sha512"][p] for p in owners.values()}, registered=records,
                  bosses=bosses, fallback=fallback, loot_tables=tables, zh_cn=languages,
                  no_zh_file=missing, model_only=sorted(models - reg["item"]),
                  paxi=[p.relative_to(overlay).as_posix() for p in paths if p.is_file()])
    dest = isolated(GATE / "catalog")
    dest.mkdir(exist_ok=False)
    dump(dest / "catalog.json", report)
    lines = ["# 冬日小镇 · 冒险图鉴", "", f"专用服 {server.name} 保存后的 Forge 注册表。"
             "首领分类来自策划与实体标签。语言键和模型不证明注册，表文件不证明实际掉落。"
             "旧四线额外列出首领，缺译仅表示所选模组内未命中标准键。", "",
             "## 首领与精英", "", *[f"- {k}" for k in bosses],
             "- 暮色残响使用 minecraft:wither_skeleton 和 wt_echo 标签。王冠为带 WinterTownCrown 标志的金头盔，"
             "任务进度 wintertown_adventure:twilight_crown。", ""]
    for kind, title in [("item", "物品"), ("entity_type", "实体")]:
        rows = records[kind]
        lines.extend([f"## 注册{title}共 {len(rows)} 项，缺译 {sum(not r['zh'] for r in rows)} 项", ""])
        lines.extend(f"- {r['id']} · {r['zh'] or '缺译'} · {r['lang_key'] or '—'} · {r['jar']}" for r in rows)
    lines.extend(["", "## 战利品表及静态物品引用", ""])
    lines.extend(f"- {r['id']} · {r['source']} · {', '.join(r['items'])}" for r in tables)
    lines.extend(["", "## 数据包文件", "", *["- " + k for k in report["paxi"]],
                  "", "## 仅有物品模型的推断项", "", *["- " + k for k in report["model_only"]],
                  "", "## 未附中文文件的模组", "", *["- " + k for k in missing]])
    for source, values in languages.items():
        lines.extend(["", "## " + source, ""])
        lines.extend(f"- {k} · {str(v).replace(chr(10), ' ')}" for k, v in values.items())
    (dest / "catalog.md").write_text("\n".join(lines) + "\n", "utf8")
    print(dest, len(records["item"]), len(records["entity_type"]), len(tables),
          sum(map(len, languages.values())))
