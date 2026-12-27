import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.stream.Collectors;
import net.minecraft.core.*;
import net.minecraft.core.registries.*;
import net.minecraft.server.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.item.*;
import net.minecraft.world.level.biome.Biome;

// Compile only against the installed 1.20.1 SRG server. Invoked on the server thread.
public final class WorldProbe {
    private static String key(Holder<?> h) {
        return h.m_203543_().orElseThrow().m_135782_().toString();
    }
    private static String biomes(Iterable<Holder<Biome>> source) {
        var ids = new TreeSet<String>();
        for (var b : source) ids.add(key(b));
        return String.join(",", ids);
    }
    private static String item(ItemStack stack) {
        return BuiltInRegistries.f_257033_.m_7981_(stack.m_41720_()).toString();
    }
    public static void snapshot(Object instance) throws Exception {
        var server = (MinecraftServer) instance;
        var access = server.m_129783_().m_9598_();
        var structures = access.m_175515_(Registries.f_256944_);
        var sets = access.m_175515_(Registries.f_256998_);
        var biomes = access.m_175515_(Registries.f_256952_);
        var compass = Class.forName("com.chaosthedude.explorerscompass.util.StructureUtils");
        var overworld = server.m_129783_();
        var allowed = (List<?>) compass.getMethod("getAllowedStructureKeys", ServerLevel.class)
            .invoke(null, overworld);
        var dimensions = compass.getMethod("getGeneratingDimensionKeys", ServerLevel.class, Structure.class);
        try (var out = new PrintWriter("world.tsv", StandardCharsets.UTF_8)) {
            for (var b : biomes) out.println("biome\t" + biomes.m_7981_(b));
            for (var st : structures)
                out.println("structure\t" + structures.m_7981_(st) + "\t" + biomes(st.m_226559_()));
            for (var st : structures) {
                var id = structures.m_7981_(st);
                var dims = (List<?>) dimensions.invoke(null, overworld, st);
                out.println("compass\t" + id + "\t" + allowed.contains(id) + "\t"
                    + dims.stream().map(Object::toString).collect(Collectors.joining(",")));
            }
            for (var set : sets)
                for (var entry : set.f_210003_())
                    out.println("set\t" + sets.m_7981_(set) + "\t" + key(entry.f_210026_())
                        + "\t" + entry.f_210027_() + "\t" + set.f_210004_().getClass().getName());
            for (var level : server.m_129785_()) {
                String dim = level.m_46472_().m_135782_().toString();
                var chunks = level.m_7726_();
                out.println("dimension\t" + dim + "\t" + biomes(chunks.m_8481_().m_62218_().m_207840_()));
                for (var set : chunks.m_255415_().m_255252_())
                    for (var entry : set.m_203334_().f_210003_())
                        out.println("placement\t" + dim + "\t" + key(entry.f_210026_()));
                out.flush();
            }
            for (var entity : BuiltInRegistries.f_256780_)
                out.println("entity\t" + BuiltInRegistries.f_256780_.m_7981_(entity));
            for (var r : server.m_129894_().m_44051_()) {
                var ingredients = new ArrayList<String>();
                for (var ingredient : r.m_7527_())
                    ingredients.add(Arrays.stream(ingredient.m_43908_()).map(WorldProbe::item)
                        .sorted().collect(Collectors.joining("|")));
                var result = r.m_8043_(access);
                out.println("recipe\t" + r.m_6423_() + "\t" + BuiltInRegistries.f_256990_.m_7981_(r.m_6671_())
                    + "\t" + item(result) + "\t" + result.m_41613_() + "\t" + String.join(",", ingredients));
            }
            if (out.checkError()) throw new IOException("world.tsv");
        }
    }
}
