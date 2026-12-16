package me.vetustus.server.simplechat.formatting;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;
import java.util.function.Predicate;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Parses only the trusted template. Substitutions cannot create new placeholders or tags. */
public final class ChatFormatter {
    private static final int[] COLORS = {
        0x000000, 0x0000AA, 0x00AA00, 0x00AAAA, 0xAA0000, 0xAA00AA, 0xFFAA00, 0xAAAAAA,
        0x555555, 0x5555FF, 0x55FF55, 0x55FFFF, 0xFF5555, 0xFF55FF, 0xFFFF55, 0xFFFFFF
    };
    private static final String[] NAMES = {
        "black", "dark_blue", "dark_green", "dark_aqua", "dark_red", "dark_purple", "gold", "gray",
        "dark_gray", "blue", "green", "aqua", "red", "light_purple", "yellow", "white",
        "obfuscated", "bold", "strikethrough", "underlined", "italic", "reset"
    };
    private static final String CODES = "0123456789abcdefklmnor";
    private static final Pattern TOKEN = Pattern.compile(
            "%([a-zA-Z0-9_./-]+(?::[a-zA-Z0-9_./-]+(?: [^%]*)?)?)%|<(/?)([a-z_]+|#[0-9a-fA-F]{6})>");

    private ChatFormatter() {}

    public static List<Segment> format(String template, String message, Function<String, String> lookup,
                                       Predicate<String> hasComponent) {
        Parser parser = new Parser();
        Matcher token = TOKEN.matcher(template);
        int index = 0;
        while (token.find()) {
            parser.codes(template.substring(index, token.start()));
            String key = token.group(1);
            if (key == null) {
                parser.tag(token);
            } else if ("message".equals(key)) {
                // Vanilla clients interpret section signs even inside a literal component.
                parser.text.append(message.replace('\u00a7', '&'));
            } else {
                String value = lookup.apply(key);
                if (value == null) {
                    parser.text.append(token.group());
                } else if ("player".equals(key) || "player:name".equals(key) || hasComponent.test(key)) {
                    parser.flush();
                    parser.parts.add(new Segment(value, parser.color, parser.flags, key));
                } else if ("lp_prefix".equals(key) || "lp_suffix".equals(key) || "lp_group".equals(key)
                        || "luckperms:prefix".equals(key) || "luckperms:suffix".equals(key)
                        || "luckperms:primary_group_name".equals(key)) {
                    Integer color = parser.color;
                    int flags = parser.flags;
                    parser.codes(value);
                    parser.style(color, flags);
                } else {
                    parser.text.append(value);
                }
            }
            index = token.end();
        }
        parser.codes(template.substring(index));
        parser.flush();
        return parser.parts;
    }

    public static List<Segment> format(String template, String message, Function<String, String> lookup) {
        return format(template, message, lookup, key -> false);
    }

    /** A suggestion is plain text from the server template and never contains the message body. */
    public static String suggestion(String template, Function<String, String> lookup) {
        StringBuilder text = new StringBuilder();
        for (Segment part : format(template, "", lookup)) text.append(part.text());
        String value = text.toString();
        return value.trim().isEmpty() || value.indexOf('\n') >= 0 || value.indexOf('\r') >= 0 ? "" : value;
    }

    /** Every segment has an independent, complete style. A null color means the default color. */
    public static final class Segment {
        private final String text;
        private final Integer color;
        private final int flags;
        private final String key;

        private Segment(String text, Integer color, int flags, String key) {
            this.text = text;
            this.color = color;
            this.flags = flags;
            this.key = key;
        }

        public String key() { return key; }
        public boolean nickname() { return "player".equals(key) || "player:name".equals(key); }
        public String text() { return text; }
        public Integer color() { return color; }
        public boolean obfuscated() { return (flags & 1) != 0; }
        public boolean bold() { return (flags & 2) != 0; }
        public boolean strikethrough() { return (flags & 4) != 0; }
        public boolean underlined() { return (flags & 8) != 0; }
        public boolean italic() { return (flags & 16) != 0; }
    }

    private static final class Parser {
        final List<Segment> parts = new ArrayList<>();
        final List<Tag> tags = new ArrayList<>();
        final StringBuilder text = new StringBuilder();
        Integer color;
        int flags;

        void flush() {
            if (text.length() != 0) {
                parts.add(new Segment(text.toString(), color, flags, null));
                text.setLength(0);
            }
        }

        void style(Integer rgb, int effects) {
            flush();
            color = rgb;
            flags = effects;
        }

        void code(int index) {
            if (index < 16) {
                style(COLORS[index], 0);
            } else if (index == CODES.length() - 1) {
                style(null, 0);
            } else {
                style(color, flags | (1 << (index - 16)));
            }
        }

        void tag(Matcher token) {
            String name = token.group(3);
            if (!token.group(2).isEmpty()) {
                if (!tags.isEmpty() && tags.get(tags.size() - 1).name.equals(name)) {
                    Tag previous = tags.remove(tags.size() - 1);
                    style(previous.color, previous.flags);
                } else {
                    text.append(token.group());
                }
                return;
            }
            if (name.charAt(0) == '#') {
                tags.add(new Tag(name, color, flags));
                style(Integer.parseInt(name.substring(1), 16), flags);
                return;
            }
            for (int i = 0; i < NAMES.length; i++) {
                if (NAMES[i].equals(name)) {
                    if ("reset".equals(name)) {
                        tags.clear();
                    } else {
                        tags.add(new Tag(name, color, flags));
                    }
                    if (i < 16) {
                        style(COLORS[i], flags);
                    } else {
                        code(i);
                    }
                    return;
                }
            }
            text.append(token.group());
        }

        void codes(String input) {
            for (int i = 0; i < input.length(); i++) {
                char prefix = input.charAt(i);
                if ((prefix == '&' || prefix == '\u00a7') && i + 1 < input.length()) {
                    char marker = Character.toLowerCase(input.charAt(i + 1));
                    int index = CODES.indexOf(marker);
                    if (index >= 0) {
                        code(index);
                        i++;
                        continue;
                    }
                    if (marker == '#' || marker == 'x') {
                        int step = marker == '#' ? 1 : 2;
                        int rgb = hex(input, i + 2, step, prefix);
                        if (rgb >= 0) {
                            style(rgb, 0);
                            i += 1 + 6 * step;
                            continue;
                        }
                    }
                }
                text.append(prefix);
            }
        }

        // Accept both &#12abef and &x&1&2&a&b&e&f.
        int hex(String input, int offset, int step, char prefix) {
            int end = offset + 6 * step;
            if (end > input.length()) return -1;
            int rgb = 0;
            for (int i = offset; i < end; i += step) {
                if (step == 2 && input.charAt(i) != prefix) return -1;
                int digit = Character.digit(input.charAt(i + step - 1), 16);
                if (digit < 0) return -1;
                rgb = (rgb << 4) | digit;
            }
            return rgb;
        }
    }

    private static final class Tag {
        final String name;
        final Integer color;
        final int flags;

        Tag(String name, Integer color, int flags) {
            this.name = name;
            this.color = color;
            this.flags = flags;
        }
    }
}
