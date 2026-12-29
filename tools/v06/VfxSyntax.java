package verify;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Read-only syntax check against the official 1.20.1 CommandFunction parser.
 * Reflection keeps our package separate from the signed obfuscated default package.
 * All symbol names below are for the pinned 1.20.1 server mappings only.
 */
public final class VfxSyntax {
    private static Object init(String name) throws ReflectiveOperationException {
        return Class.forName(name).getMethod("a").invoke(null);
    }

    public static void main(String[] args) throws Exception {
        init("aa"); // SharedConstants.tryDetectVersion
        init("acs"); // Bootstrap.bootStrap
        var lookup = init("me"); // VanillaRegistries.createLookup
        var context = Class.forName("dm");
        var factory = Arrays.stream(context.getMethods())
                .filter(m -> m.getParameterCount() == 2 && m.getParameterTypes()[0].isInstance(lookup)
                        && m.getReturnType() == context).findFirst().orElseThrow();
        var ctx = factory.invoke(null, lookup, Class.forName("cay").getField("f").get(null));
        var commands = Class.forName("dt");
        var selection = Class.forName("dt$a");
        var handler = commands.getConstructor(selection, context).newInstance(selection.getEnumConstants()[0], ctx);
        var dispatcher = commands.getMethod("a").invoke(handler);
        var stack = Class.forName("ds");
        var src = Arrays.stream(stack.getConstructors()).filter(c -> c.getParameterCount() == 9)
                .findFirst().orElseThrow().newInstance(Class.forName("dr").getField("a").get(null),
                        null, null, null, 2, "verify", null, null, null);
        var resource = Class.forName("acq");
        var parse = Class.forName("dn").getMethod("a", resource,
                Class.forName("com.mojang.brigadier.CommandDispatcher"), stack, List.class);
        var id = resource.getConstructor(String.class).newInstance("wintertown_fx:test");
        int count = 0;
        try (var files = Files.walk(Path.of(args[0]))) {
            for (var path : files.filter(p -> p.toString().endsWith(".mcfunction")).toList()) {
                var lines = new ArrayList<String>();
                for (String line : Files.readAllLines(path)) {
                    // Substitute registry arguments only. Mod entity IDs are checked separately.
                    lines.add(line.replace("eternal_starlight:energy_block", "minecraft:redstone_lamp")
                            .replaceAll("(type=!?)(?:twilightforest|goety|cataclysm|undergarden|aether|lost_aether_content|eternal_starlight):[a-z_]+",
                                    "$1minecraft:pig")
                            .replace("twilightforest:violet_force_field", "minecraft:stone")
                            .replace("lootr:lootr_chest", "minecraft:chest"));
                }
                try {
                    parse.invoke(null, id, dispatcher, src, lines);
                    count++;
                } catch (ReflectiveOperationException error) {
                    throw new IllegalArgumentException(path.toString(), error.getCause());
                }
            }
        }
        System.out.println("Parsed " + count + " functions");
    }
}
