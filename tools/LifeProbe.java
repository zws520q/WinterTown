import java.lang.instrument.Instrumentation;
import java.lang.reflect.Method;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.Executor;

// Read the 1.20.1 SRG runtime through its own classloader, without adding a mod.
public final class LifeProbe {
    private static ClassLoader loader;

    private static Class<?> type(String name) throws Exception {
        return Class.forName(name, true, loader);
    }

    private static void snapshot(Executor server) throws Exception {
        Object manager = server.getClass().getMethod("m_129889_").invoke(server);
        Collection<?> advancements = (Collection<?>) manager.getClass().getMethod("m_136028_").invoke(manager);
        Set<String> ids = new TreeSet<>();
        for (Object entry : advancements)
            ids.add(entry.getClass().getMethod("m_138327_").invoke(entry).toString());
        Files.write(Path.of("runtime-advancements.txt"), ids);
        Class<?> forge = type("net.minecraftforge.registries.ForgeRegistries");
        Class<?> registry = type("net.minecraftforge.registries.IForgeRegistry");
        Class<?> block = type("net.minecraft.world.level.block.Block");
        Class<?> item = type("net.minecraft.world.item.Item");
        Class<?> stack = type("net.minecraft.world.item.ItemStack");
        Method food = stack.getMethod("getFoodProperties", type("net.minecraft.world.entity.LivingEntity"));
        Method nutrition = type("net.minecraft.world.food.FoodProperties").getMethod("m_38744_");
        Class<?> sol = type("com.cazsius.solcarrot.SOLCarrotConfig");
        Method counts = sol.getMethod("shouldCount", item);
        List<String> rows = new ArrayList<>();
        for (String key : List.of("getBaseHearts", "getHeartsPerMilestone", "getMilestones",
                                  "getMinimumFoodValue", "getBlacklist", "getWhitelist",
                                  "shouldResetOnDeath", "limitProgressionToSurvival"))
            rows.add("config\t" + key + "\t" + sol.getMethod(key).invoke(null));
        for (String name : List.of("BLOCKS", "ITEMS")) {
            Object reg = forge.getField(name).get(null);
            for (Object value : (Iterable<?>) reg) {
                String id = registry.getMethod("getKey", Object.class).invoke(reg, value).toString();
                if (name.equals("BLOCKS")) {
                    Object def = block.getMethod("m_49965_").invoke(value);
                    rows.add("block\t" + id + "\t" + block.getMethod("m_7705_").invoke(value)
                             + "\t" + block.getMethod("m_49966_").invoke(value)
                             + "\t" + def.getClass().getMethod("m_61056_").invoke(def));
                } else {
                    Object sample = item.getMethod("m_7968_").invoke(value);
                    Object props = food.invoke(sample, (Object) null);
                    Object base = item.getMethod("m_41473_").invoke(value);
                    rows.add(String.join("\t", "item", id, item.getMethod("m_5524_").invoke(value).toString(),
                        stack.getMethod("m_41780_").invoke(sample).toString(),
                        props == null ? "-" : nutrition.invoke(props).toString(),
                        base == null ? "-" : nutrition.invoke(base).toString(),
                        counts.invoke(null, value).toString(), value.getClass().getName()));
                }
            }
        }
        Files.write(Path.of("registry.tmp"), rows);
        Files.move(Path.of("registry.tmp"), Path.of("registry.tsv"));
        Path classes = Path.of("world-probe");
        if (Files.isRegularFile(classes.resolve("WorldProbe.class"))) {
            try (var bridge = new java.net.URLClassLoader(new java.net.URL[]{classes.toUri().toURL()}, loader)) {
                bridge.loadClass("WorldProbe").getMethod("snapshot", Object.class).invoke(null, server);
            }
            Files.createFile(Path.of("probe.done"));
        }
    }

    private static void failed(Throwable error) {
        error.printStackTrace();
        try { Files.writeString(Path.of("probe.error"), error.toString()); }
        catch (Exception e) { e.printStackTrace(); }
    }

    public static void premain(String args, Instrumentation instrumentation) {
        Thread thread = new Thread(() -> {
            try {
                while (!Files.exists(Path.of("registry.request"))) Thread.sleep(250);
                Class<?> hooks = Arrays.stream(instrumentation.getAllLoadedClasses())
                    .filter(c -> c.getName().equals("net.minecraftforge.server.ServerLifecycleHooks"))
                    .findFirst().orElseThrow();
                loader = hooks.getClassLoader();
                Executor server = (Executor) hooks.getMethod("getCurrentServer").invoke(null);
                server.execute(() -> {
                    try { snapshot(server); } catch (Throwable error) { failed(error); }
                });
            } catch (Throwable error) { failed(error); }
        }, "WinterTown registry request");
        thread.setDaemon(true);
        thread.start();
    }
}
