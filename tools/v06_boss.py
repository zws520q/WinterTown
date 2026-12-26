"""Reconcile authored boss routes with world-probe and Explorer's Compass evidence."""
from collections import Counter
import hashlib

import alpha
import v06
from pack import read_json, require
from v05 import dump

# Chapter, route, registered entity, actual site or prerequisite, encounter.
ROUTES = """
A01 守门人 eternal_starlight:the_gatekeeper eternal_starlight:portal_ruins_{} 遗迹切磋
A01 星光傀儡 eternal_starlight:starlight_golem eternal_starlight:golem_forge 场地战
A01 月藤巨物 eternal_starlight:lunar_monstrosity eternal_starlight:cursed_garden 场地战
A01 永冻 eternal_starlight:permafrost eternal_starlight:golem_forge 同址触发
A02 滑行魔石 aether:slider aether:bronze_dungeon 唤醒
A02 武神女王 aether:valkyrie_queen aether:silver_dungeon 奖牌挑战
A02 烈阳巨灵 aether:sun_spirit aether:gold_dungeon 对话挑战
A02 狂瞳龙卷 deep_aether:eots_controller deep_aether:brass_dungeon 黄铜地牢
A02 帝王云鲸 lost_aether_content:aerwhale_king lost_aether_content:platinum_dungeon 铂金地牢
A02 远古地牢 - ancient_aether:ancient_dungeon 流程地点
A02 变异箭毒花 ancient_aether:mutated_aechor_plant ancient_aether:sentry_laboratory 哨兵实验室
A03 遗忆守卫 undergarden:forgotten_guardian undergarden:catacombs 墓穴
A04 娜迦 twilightforest:naga twilightforest:naga_courtyard 场地战
A04 巫妖 twilightforest:lich twilightforest:lich_tower 场地战
A04 米诺菇 twilightforest:minoshroom twilightforest:labyrinth 地下迷宫
A04 九头蛇 twilightforest:hydra twilightforest:hydra_lair 场地战
A04 幻影骑士 twilightforest:knight_phantom twilightforest:knight_stronghold 哥布林堡垒
A04 暮初恶魂 twilightforest:ur_ghast twilightforest:dark_tower 恶魂塔
A04 雪怪首领 twilightforest:alpha_yeti twilightforest:yeti_cave 场地战
A04 冰雪女王 twilightforest:snow_queen twilightforest:aurora_palace 极光宫殿
A04 巨魔 twilightforest:troll twilightforest:troll_cave 流程地点
A04 暮色王冠 - twilightforest:final_castle 前置地点，屋顶触发数据包试炼
A05 末影守卫 cataclysm:ender_guardian cataclysm:ruined_citadel 场地战
A05 下界合金巨兽 cataclysm:netherite_monstrosity cataclysm:soul_black_smith 场地战
A05 远古遗魂 cataclysm:ancient_remnant cataclysm:cursed_pyramid 项链唤醒
A05 先驱者 cataclysm:the_harbinger cataclysm:ancient_factory 下界之星唤醒
A05 烈焰魔 cataclysm:ignis cataclysm:burning_arena 前置地点，祭坛投入炽燃余烬
A05 利维坦 cataclysm:the_leviathan cataclysm:sunken_city 前置地点，祭坛投入深渊祭品
A05 咒翼灵骸 cataclysm:maledictus cataclysm:frosted_prison 钥匙解封
A05 斯库拉 cataclysm:scylla cataclysm:acropolis 场地战
A06 大臣 goety:minister - 村庄袭击，无固定首领建筑
A06 维齐尔 goety:vizier minecraft:mansion 前置地点，林地府邸用黑暗卷轴
A06 使徒 goety:apostle - 下界安息仪式，无固定首领建筑
A06 红石巨兽 goety:redstone_monstrosity - 友方构装，任务禁用敌对袭击生成
A06 末影守望者 goety:ender_keeper goety:final_terminal 前置地点，虚空神龛投入虚空碎片
MC 下界要塞 - betterfortresses:fortress 流程地点
MC 堡垒遗迹 - minecraft:bastion_remnant 流程地点
MC 要塞 - betterstrongholds:stronghold 末地传送门前置
MC 末影龙 minecraft:ender_dragon - 末地主岛，无对应自然结构
"""


# The locked YUNG configs disable these sites. Strongholds are disabled
# directly by DisableVanillaStrongholdsMixin, without a TOML switch.
DISABLED_SITES = {
    "minecraft:" + name for name in (
        "fortress", "stronghold", "desert_pyramid", "jungle_pyramid", "mineshaft",
        "mineshaft_mesa", "monument", "swamp_hut",
    )
}


def check_sites(sites):
    blocked = DISABLED_SITES.intersection(sites)
    require(not blocked, f"Disabled YUNG sites: {sorted(blocked)}")


def build(out):
    check_sites(line.split()[3] for line in ROUTES.strip().splitlines())
    structs = read_json(out / "evidence/structures.json")
    entities = set(read_json(out / "evidence/entities.json"))
    route_rows = []
    books = {k:read_json(alpha.BOOK / f"chapters/{k}.snbt")["quests"]
             for k in ("a01", "a02", "a03", "a04", "a05", "a06", "b00")}
    for line in ROUTES.strip().splitlines():
        ch, title, entity, key, method = line.split()
        require(entity == "-" or entity in entities, entity)
        # 要塞 alone also matches the Nether and Twilight Forest descriptions.
        term = f"结构指南针搜索「{structs[key]['keyword']}」" if ch == "MC" and key != "-" else title
        tasks = [{"chapter": k, "title": q["title"], "id": q["id"]} for k in (ch.lower(), "b00")
                 for q in books.get(k, []) if (q["title"].endswith("· " + title) if k == "b00" and ch != "MC" else
                 term in q["title"] or term in "".join(q["description"]))]
        for variant in (["cold","common","desert","forest","jungle"] if "{}" in key else [""]):
            site = key.format(variant)
            rec = structs[site] if site != "-" else {}
            status = "无固定结构" if not rec else ("指南针可列出" if rec.get("keyword") else "受限")
            fallback = {"使徒":["minecraft:the_nether"], "大臣":["minecraft:overworld"],
                        "末影龙":["minecraft:the_end"]}
            role = ("无固定结构" if not rec else "前置" if "前置" in method or method == "流程地点" else "战斗场地")
            route_rows.append(dict(chapter=ch, boss=title, entity=None if entity=="-" else entity,
                                   encounter=method, role=role, status=status, tasks=tasks,
                                   structure_id=rec.get("id"), keyword=rec.get("keyword"),
                                   dimensions=rec.get("dimensions",fallback.get(title,[])), evidence=rec))
    keywords = sorted({r["keyword"] for r in route_rows if r["keyword"]})
    report = dict(routes=route_rows, counts=dict(Counter(r["chapter"] for r in route_rows)),
                  gaps=dict(no_linked_task=sorted({r["boss"] for r in route_rows if not r["tasks"]}),
                            restricted=[r["structure_id"] for r in route_rows if r["status"] == "受限"],
                            no_fixed_site=[r["boss"] for r in route_rows if not r["structure_id"]]),
                  sources=["s7/world.tsv", "s7/config/explorerscompass-common.toml", "evidence/compass.txt",
                           "s7/mods", "client/resourcepacks", "alpha/config/ftbquests/quests/chapters"],
                  statuses=dict(Counter(r["status"] for r in route_rows)), keywords=keywords,
                  verification="s7 服务端注册与指南针允许列表实测，按客户端默认翻译和字节码推导关键词。未点选 GUI，未保证搜索半径内命中。结构 ID 用于核验，不代表可用作检索词。")
    check_sites(r["structure_id"] for r in route_rows)
    dump(out / "boss_structures.json", report)
    catalogue = read_json(out / "v06_catalog.json")
    server = out / "s7"
    compass = dict(sorted((r["structure_id"], r["keyword"]) for r in route_rows if r["keyword"]))
    hashes = read_json(server / "sha512.json")
    require(hashes == {k: v[0] for k, v in v06.inventory("server").items()}, "Server hash drift")
    probe = {name: hashlib.sha512((server / name).read_bytes()).hexdigest()
             for name in ("registry.tsv", "world.tsv", "runtime-advancements.txt")}
    dump(v06.LOCK.with_name("registry.json"), dict(
        server=hashes, probe_sha512=probe, compass=compass,
        dungeons=sorted(r["id"] for r in catalogue["dungeons"]),
        food={r["id"]: r["nutrition"] for r in catalogue["mods"]["kaleidoscope_cookery"]["food"]}))
    dump(v06.LOCK.with_name("compass.json"), compass)
    print(report["counts"], report["statuses"], len(keywords))


if __name__ == "__main__":
    build(v06.GATE)
