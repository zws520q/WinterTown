package town.winter.orders;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;

/** An immutable copy of the authoring data, shared by the two server types. */
final class Guests {
    record Person(String name, String title, String place, String favorite, String hand, String color,
                  boolean hat, String skin, String quote, String encounter, String settled, String story, String gate,
                  String requirement, JsonObject profile, JsonObject dialogues, JsonObject faction,
                  List<List<String>> pages) {
        boolean founder() { return "initial".equals(gate); }

        boolean takesOrders() { return profile != null; }

        Item icon() {
            return BuiltInRegistries.f_257033_.m_7745_(new ResourceLocation(hand));
        }
    }

    record Train(String name, List<String> visitors) {}
    record Book(List<Train> trains, List<String> specials, Map<String, Person> cast) {}

    private static Book read() {
        try (var stream = Objects.requireNonNull(Guests.class.getResourceAsStream("visitors.json"));
             var reader = new InputStreamReader(stream, StandardCharsets.UTF_8)) {
            return new Gson().fromJson(reader, Book.class);
        } catch (IOException e) {
            throw new IllegalStateException("WinterTown guestbook is unreadable", e);
        }
    }

    static final Book BOOK = read();
    static final List<List<String>> TRAINS = BOOK.trains().stream().map(Train::visitors).toList();

    static Person person(String id) {
        return BOOK.cast().get(id);
    }

    static String trainName(List<String> riders) {
        if (!riders.isEmpty()) {
            for (Train t : BOOK.trains()) if (t.visitors().contains(riders.get(0))) return t.name();
        }
        return "今日无新旅客";
    }

    private Guests() {}
}
