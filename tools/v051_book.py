"""Validate the frozen parent map and optional life expansion without activating rewards."""
from pathlib import Path

import alpha
import quest_policy
from pack import read_json, require


def history(book):
    current = {}

    def add(obj, parent):
        key = obj["id"]
        require(key not in current, key)
        current[key] = parent

    for group in read_json(book / "chapter_groups.snbt")["chapter_groups"]:
        add(group, "group")
    for path in (book / "chapters").glob("*.snbt"):
        ch = read_json(path)
        add(ch, path.stem)
        for link in ch.get("quest_links", []):
            add(link, "link:" + link["linked_quest"])
        for quest in ch["quests"]:
            add(quest, "quest:" + path.stem)
            for kind in ("task", "reward"):
                for child in quest.get(kind + "s", []):
                    add(child, kind + ":" + quest["id"])
    for version, count in (("legacy", 149), ("v04", 907), ("v05", 1290)):
        old = read_json(Path(__file__).with_name(version + "_quest_ids.json"))
        require(len(old) == count and old.items() <= current.items(), version + " history")
    return current


def check(book=alpha.BOOK):
    quest_policy.check_life(quest_policy.LIFE)
    ids = history(book)
    if not (book / "chapters/l00.snbt").exists():
        require(len(ids) == 1290, "Unexpected pre-expansion IDs")
        return alpha.check_book(book)
    return alpha.check_book(book, life=True)
