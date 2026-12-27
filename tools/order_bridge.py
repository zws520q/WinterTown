"""Compile only WinterTown code against the pinned Forge server and its SRG libraries."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from pack import ROOT, require
import resident_orders as orders
import visitor_catalog

BRIDGE = ROOT / "residents/bridge"
JAR = "wintertown-orders-1.20.1-0.5.0.jar"
CLIENT_VERSION = "1.20.1-20230612.114412"
CLIENT_JAR = f"client-{CLIENT_VERSION}-srg.jar"
MANIFEST = b"Manifest-Version: 1.0\r\nMixinConfigs: wintertown_orders.mixins.json\r\n\r\n"


def order_book():
    # Read the same catalog used to write the SNBT. There is no second list
    # of IDs or names to change when editing an order.
    def args(*values):
        return ", ".join(json.dumps(v, ensure_ascii=False) for v in values)

    actors = orders.catalog()
    initial = ", ".join(f"0x{orders.key(actors[r], 4)}L" for r in orders.PLACES)
    records, dailies = [], []
    for role, actor in actors.items():
        row = actor["order"]
        main = args(actor["name"], row["item"], row["count"], orders.faction(role),
                    "wt_snow_" + actor["contribution"])
        records.append(f'        0x{orders.key(actor, 4)}L, new Entry({main})')
        daily = actor["daily"]
        fields = args(role, actor["name"], orders.faction(role), orders.daily_address(actor),
                      orders.daily_page(role), daily["thanks"])
        goods = [f'new Good({args(g["item"], g["goods"], g["unit"], g["count"], g["line"])})'
                 for g in daily["items"]]
        dailies.append(f"        new Daily({fields}, List.of(" + ", ".join(goods) + "))")
    return """package town.winter.orders;
import java.util.List;
import java.util.Map;
final class OrderBook {
    record Entry(String resident, String item, int quantity, String faction, String flag) {}
    record Good(String id, String name, String unit, int count, String line) {}
    record Daily(String role, String resident, String faction, String address, String page,
                 String thanks, List<Good> goods) {}
    static final List<Long> INITIAL_TASKS = List.of(""" + initial + """);
    static final Map<Long, Entry> BY_TASK = Map.of(
""" + ",\n".join(records) + ");\n    static final List<Daily> DAILY = List.of(\n" + ",\n".join(dailies) + ");\n}\n"


def build(libraries, jars, dest, *, client_srg=None):
    javac = shutil.which("javac")
    require(javac, "Install a JDK 17 with javac on PATH to build the order bridge")
    require(libraries.is_dir(), "Supply the installed Forge 47.4.32 server --libraries directory")
    libs = sorted(libraries.rglob("*.jar"))
    require({"server-1.20.1-20230612.114412-srg.jar", "forge-1.20.1-47.4.32-universal.jar",
             "mixin-0.8.5.jar"} <= {p.name for p in libs}, "Expected Forge 47.4.32 server libraries")
    libs.sort(key=lambda p: not p.name.endswith("-srg.jar"))
    if client_srg is None:
        client_srg = libraries / "net/minecraft/client" / CLIENT_VERSION / CLIENT_JAR
    require(client_srg.is_file() and client_srg.name == CLIENT_JAR,
            f"Supply the installed Forge client --client-srg path to {CLIENT_JAR}")
    # The client jar includes the shared game classes as well. Its GUI signatures
    # are used only by the physical client event subscriber.
    libs.insert(0, client_srg)
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        # Compile against the same nested APIs that Forge loads from OELib and Create.
        # They are never copied into the extension or installed as extra mods.
        nested = []
        for host, api in (
            ("oelib-forge-1.20.1-0.3.2.jar", "network-forge-1.20.1-0.3.2.jar"),
            ("create-1.20.1-6.0.8.jar", "Ponder-Forge-1.20.1-1.0.91.jar"),
        ):
            provider = next((p for p in jars if p.name == host), None)
            require(provider is not None, f"Missing pinned {host}")
            with zipfile.ZipFile(provider) as archive:
                name = "META-INF/jarjar/" + api
                require(name in archive.NameToInfo, f"Missing nested {api}")
                nested.append(temp / api)
                nested[-1].write_bytes(archive.read(name))
        classpath = os.pathsep.join(p.resolve().as_posix() for p in [*libs, *jars, *nested])
        classes = temp / "classes"
        classes.mkdir()
        generated = temp / "OrderBook.java"
        generated.write_text(order_book(), encoding="utf8")
        sources = sorted((BRIDGE / "src").rglob("*.java"))
        # A response file keeps the long Windows class path out of the command line.
        options = temp / "classpath.args"
        options.write_text(f'-classpath "{classpath}"\n', encoding="utf8")
        proc = subprocess.run([javac, "-J-Dfile.encoding=UTF-8", "-encoding", "UTF-8", "-proc:none",
                               "--release", "17", "@" + str(options), "-d", str(classes),
                               str(generated), *map(str, sources)], capture_output=True)
        require(proc.returncode == 0, "Order bridge compile failed\n" + proc.stderr.decode("utf8", "replace"))
        entries = {"META-INF/MANIFEST.MF": MANIFEST, visitor_catalog.PATH: visitor_catalog.resource()}
        for folder in (BRIDGE / "resources", classes):
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    entries[path.relative_to(folder).as_posix()] = path.read_bytes()
        require("town/winter/orders/mixin/DeliveryMixin.class" in entries, "Missing delivery mixin")
        require("town/winter/orders/TownEvents.class" in entries, "Missing visitor events")
        require("town/winter/orders/" + visitor_catalog.VIVIAN_SKIN in entries, "Missing local Vivian skin")
        require("town/winter/orders/client/TownScreen.class" in entries, "Missing guestbook screen")
        with zipfile.ZipFile(dest, "x") as archive:
            for name, data in entries.items():
                info = zipfile.ZipInfo(name)
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
