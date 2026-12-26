"""Reconcile the isolated server, both client stages and the two catalog exports."""
import hashlib
import re
import sys
import tomllib

from pack import require, read_json
import v05
import v051
import v051_book
import v051_catalog as catalog
import v051_gate as gate
import v051_schematics as bp


def validate():
    server, client, rc = (v051.isolated(v051.GATE / s) for s in ("s5", "client-v051-rc", "rc-client"))
    gate.audit(server)
    gate.client_audit()
    # Retain the catalog's original raw SHA. Forge can enumerate identical rows in different orders.
    original = v051.isolated(v051.GATE / "final")
    data = catalog.build(original, client)
    snapshot = (server / "registry.tsv").read_bytes()
    require(sorted(snapshot.splitlines()) == sorted((original / "registry.tsv").read_bytes().splitlines()),
            "Live registry differs from catalog")
    require(v051.audit("server", server)["sha512"] == read_json(server / "sha512.json")
            == data["jars"]["server"], "Server mismatch")
    folder = v051.GATE / "catalog"
    require(data == read_json(folder / "catalog.json") and
            catalog.markdown(data) == (folder / "catalog.md").read_text("utf8"), "Catalog drift")
    require(all(r["zh_cn"] or r.get("reference") for r in data["records"]), "Unlabelled entry")
    require(v051.audit("client", rc)["sha512"] == data["jars"]["client"], "Client mismatch")
    for root in (client, rc):
        require(bp.templates(read_json(bp.STATES), root / bp.REL) == data["schematics"], str(root))
    require(v051_book.check(client / "config/ftbquests/quests") == 614, "Client book")
    require(len(v051_book.history(rc / "config/ftbquests/quests")) == 1290, "Prior client history")
    report = read_json(server / "audit.json")
    known = ("net/minecraft/client/gui/screens/Screen for invalid dist DEDICATED_SERVER",
             "File /things/.mcassetsroot does not exist in classpath",
             "Failed to retrieve the latest mod versions from https://raw.githubusercontent.com/Majrusz/")
    require(all(any(key in line for key in known) for line in report["errors"]), "New server error")
    report["delta"] = {}
    for m in read_json(v051.LOCK)["mods"]:
        name = m["filename"]
        hashes = {side: hashlib.sha512((root / "mods" / name).read_bytes()).hexdigest()
                  for side, root in (("client", client), ("server", server))}
        require(set(hashes.values()) == {m["sha512"]}, name)
        report["delta"][name] = hashes
    order = ["wintertown", "wintertown_create", "wintertown_adventure"]
    for root in (server, client, rc):
        paxi = root / "config/paxi"
        require(read_json(paxi / "datapack_load_order.json")["loadOrder"] == order, "Paxi")
        require(all((paxi / "datapacks" / name / "pack.mcmeta").is_file() for name in order), "Packs")
    for path in (client / "config/ftbquests/quests/chapters").glob("*.snbt"):
        installed = (server / path.relative_to(client)).read_text("utf8")
        pattern = r'"?id"?\s*:\s*"([0-7][0-9A-F]{15})"'
        require(sorted(re.findall(pattern, installed)) == sorted(re.findall(pattern, path.read_text("utf8"))),
                path.name)
    cfg = tomllib.loads((v051.BASE / v051.CONFIG).read_text("utf8"))
    for group in cfg.values():
        for key, value in group.items():
            method = {"resetOnDeath": "shouldResetOnDeath",
                      "limitProgressionToSurvival": "limitProgressionToSurvival"}.get(
                          key, "get" + key[0].upper() + key[1:])
            require(data["config"][method] == str(value).lower().replace("'", ""), method)
    for r in data["records"]:
        if r["kind"] == "item":
            expected = (r["base_nutrition"] or 0) >= 2 and r["id"] not in cfg["filtering"]["blacklist"]
            require(r["counts"] == expected, r["id"])
    report.update(command=sys.argv, registry_sha512=hashlib.sha512(snapshot).hexdigest(),
                  catalog_registry_sha512=data["registry_sha512"], matched_rows=len(snapshot.splitlines()),
                  schematics=data["schematics"], counts_by_side={s: len(v) for s, v in data["jars"].items()},
                  config=data["config"], core_items=len(catalog.CORE_IDS),
                  languages=sum(map(len, data["languages"].values())),
                  categories=data["categories"], counted=data["counted"], paxi=order,
                  added=data["added"], missing=data["missing"])
    v05.dump(v051.GATE / "evidence/phase3/acceptance.json", report)
    print(report["counts_by_side"], "verified", len(report["delta"]), "dual SHA-512 pairs",
          report["counts"], report["core_items"], report["languages"])


if __name__ == "__main__":
    validate()
