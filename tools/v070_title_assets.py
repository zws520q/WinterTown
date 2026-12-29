"""Draw the approved WinterTown title assets as separate, original raster layers."""
import argparse
from pathlib import Path
import random

from PIL import Image, ImageColor, ImageDraw, ImageFont


def gradient(draw, y0, y1, top, bottom, width):
    start, stop = ImageColor.getrgb(top), ImageColor.getrgb(bottom)
    for y in range(y0, y1):
        a = (y-y0)/(y1-y0-1)
        draw.line((0, y, width, y), tuple(round(x+(z-x)*a) for x, z in zip(start, stop)))


def pine(draw, x, ground, height, palette):
    trunk, pine, ice, shadow = palette
    width = int(height*.28)
    draw.rectangle((x-2, ground-16, x+3, ground), trunk)
    for tier in (0, 1, 2):
        y = ground-height+int(height*tier*.19)
        base = int(height*(.34+tier*.10))
        half = int(width*(.47+tier*.25))
        draw.polygon([(x, y), (x-half, y+base), (x+half, y+base)], pine)
        draw.polygon([(x, y), (x, y+base-5), (x-half, y+base)], ice)
        draw.polygon([(x, y), (x+half, y+base), (x+half//3, y+base-4)], shadow)


def chalet(draw, x, ground, width, height, dark=False):
    y = ground-height
    ridge = x+round(width*.44)
    roof = y-round(width*.37)
    wall = "#6d4a40" if not dark else "#493d40"
    draw.rectangle((x, y, x+width, ground), wall)
    draw.polygon([(ridge, roof), (x+width+8, y+4), (x-10, y+4)], "#46323b")
    draw.polygon([(ridge, roof), (ridge+round(width*.31), roof+2),
                  (x+width+16, y+4), (ridge+round(width*.37), y+4)], "#93b7ce")
    draw.line((x-10, y+4, ridge, roof, ridge+round(width*.31), roof+2,
               x+width+16, y+4), "#dfedf4", width=max(2, width//24))
    for row in range(y+8, ground, 7):
        draw.line((x+1, row, x+width-1, row), "#825d4b" if not dark else "#554348")
    for at in (.19, .66):
        wx = x+int(width*at)
        wy = y+int(height*.37)
        size = max(7, width//8)
        draw.rectangle((wx-2, wy-2, wx+size+2, wy+size+2), "#3e3032")
        draw.rectangle((wx, wy, wx+size, wy+size), "#edaf61")
        draw.rectangle((wx+2, wy+2, wx+size-2, wy+size-2), "#ffd88d")
        draw.line((wx, wy+size//2, wx+size, wy+size//2), "#865039")
        draw.line((wx+size//2, wy, wx+size//2, wy+size), "#865039")
        draw.line((wx-3, wy+size+3, wx+size+3, wy+size+3), "#bdd2df", width=2)
    draw.line((x-6, ground, x+width+6, ground), "#d7e5ed", width=4)


def lamp(draw, x, foot, height):
    y = foot-height
    draw.line((x, y, x, foot), "#1a2b3d", width=5)
    draw.rectangle((x-7, y-14, x+7, y+8), "#263040")
    draw.rectangle((x-5, y-11, x+5, y+6), "#ffd88c")
    draw.line((x-9, y-15, x+9, y-15), "#ccdde8", width=3)
    draw.line((x, y-11, x, y+6), "#98734e", width=2)


def backdrop():
    width, height = 960, 540
    rnd = random.Random(7012026)
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)
    gradient(draw, 0, height, "#091528", "#6081a0", width)
    for radius in range(68, 26, -4):
        color = (36+(68-radius)//3, 60+(68-radius)//2, 84+(68-radius)//2)
        draw.ellipse((785-radius, 113-radius, 785+radius, 113+radius), color)
    draw.ellipse((755, 83, 815, 143), "#fbefc6")
    for _ in range(370):
        x, y = rnd.randrange(width), rnd.randrange(322)
        radius = 1 if rnd.randrange(12) else 2
        shade = rnd.choice(("#354f6b", "#486581", "#7392aa", "#97b5c9", "#d6e9f1"))
        draw.rectangle((x, y, x+radius-1, y+radius-1), shade)
    for base, fill, light, shadow in ((344,"#496382","#7e9bb6","#374c69"),
                                       (367,"#304968","#6a87a6","#223b56")):
        for x in range(-92, 1060, 94):
            origin = x+rnd.randint(-20, 20)
            peak = base-rnd.randint(92, 184)
            spread = rnd.randint(71, 125)
            draw.polygon(((origin-spread, base), (origin, peak), (origin+spread, base)), fill)
            draw.polygon(((origin, peak), (origin+spread, base), (origin+13, base)), shadow)
            draw.polygon(((origin-spread//3, peak+(base-peak)//3), (origin, peak),
                          (origin+spread//3, peak+(base-peak)//3), (origin+9, peak+31),
                          (origin-8, peak+42)), light)
    draw.polygon(((0, 373), (125, 347), (315, 351), (475, 331), (699, 352), (960, 352),
                  (960, 540), (0, 540)), "#496780")
    draw.polygon(((469, 351), (506, 351), (485, 391), (557, 440), (531, 482), (508, 540),
                  (355, 540), (457, 473), (495, 438), (437, 396)), "#7995aa")
    draw.polygon(((486, 353), (498, 356), (474, 393), (536, 440), (502, 481),
                  (432, 540), (395, 540), (473, 468), (519, 440), (454, 393)), "#8ba7b9")
    mid = ("#253d52", "#24465f", "#9eb9ca", "#6589a5")
    for x in range(-7, 984, 17):
        if 428 < x < 526:
            continue
        pine(draw, x+rnd.randint(-8, 8), rnd.randint(355, 392), rnd.randint(37, 87), mid)
    for x, ground, w, h in ((230,391,71,32),(296,381,57,28),(358,374,48,25),(533,376,44,25),
                            (586,384,57,25),(658,401,64,34),(28,418,76,40),(127,438,102,53),
                            (744,439,103,56),(863,420,73,42)):
        chalet(draw, x, ground, w, h, w < 80)
    near = ("#152738", "#1a334b", "#c1d5df", "#7e9db5")
    for x, y, tall in ((25,469,133),(84,450,111),(239,439,111),(703,451,108),
                      (875,470,140),(932,457,117)):
        pine(draw, x, y, tall, near)
    for x, foot, tall in ((165,448,41),(290,415,31),(396,395,19),(563,398,22),(667,424,30),(809,454,44)):
        lamp(draw, x, foot, tall)
    for left in (True, False):
        polar = lambda value: value if left else width-1-value
        for index in range(7):
            x = index*30-7
            y = 444 + index*10
            draw.line((polar(x), y, polar(x+36), y+11), "#273c53", width=4)
            draw.line((polar(x), y-2, polar(x+36), y+9), "#a2bdce", width=2)
            draw.line((polar(x), y-7, polar(x), y+18), "#23364e", width=4)
    for _ in range(115):
        x, y = rnd.randrange(width), rnd.randrange(340, height)
        if rnd.random() < .65:
            draw.rectangle((x, y, x+1, y+1), rnd.choice(("#8eabbd","#bfd6df","#adc7d7")))
    return image.resize((width*2, height*2), Image.Resampling.NEAREST)


def wordmark(font_path):
    image = Image.new("RGBA", (880, 176))
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(font_path, 103)
    english = ImageFont.truetype(font_path, 30)
    for x, char in zip((236, 372, 508, 644), "冬日小镇"):
        draw.text((x+2, 61+3), char, font=font, fill="#142b40", anchor="mm")
        draw.text((x, 61), char, font=font, fill="#fff3d8", anchor="mm")
    for x, char in zip(range(282, 598, 35), "WINTERTOWN", strict=True):
        draw.text((x,149), char, font=english, fill="#bfe2e9", anchor="mm")
    for left, right in ((14,182),(698,866)):
        draw.line((left,150,right,150), fill="#98c3d5", width=2)
        center = (left+right)//2
        draw.polygon(((center,143),(center+7,150),(center,157),(center-7,150)), outline="#c1e2e8")
    return image


def button(width, background, border, focus=False, pressed=False):
    image = Image.new("RGBA", (width*4, 80), background)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0,0,width*4-1,79), outline=border, width=4 if focus else 2)
    for x, sign in ((20, 1), (width*4-21, -1)):
        if focus:
            draw.polygon(((x-sign*3,30), (x+sign*8,40), (x-sign*3,50)), fill=border)
        else:
            draw.polygon(((x,36),(x+4,40),(x,44),(x-4,40)), fill=border)
    if pressed:
        draw.line((4,4,width*4-5,4), fill="#07151f", width=3)
    return image


def build(output, font):
    output.mkdir(parents=True, exist_ok=True)
    backdrop().save(output/"snow-town.png")
    wordmark(font).save(output/"wordmark.png")
    for width, prefix in ((192,"main"), (94,"tool")):
        for state, background, border in (("normal","#10253B","#94BBCB"), ("hover","#203C52","#BBD9E6"),
                                           ("focus","#284459","#FFDB93"), ("down","#0B1D2F","#94BBCB"),
                                           ("disabled","#19283B","#708597")):
            button(width, background, border, state=="focus", state=="down").save(output/f"{prefix}-{state}.png")


def layout():
    assets = "[source:local]config/fancymenu/assets/"

    def block(name, values):
        return name+" {\n"+ "".join(f"  {key} = {value}\n" for key, value in values.items())+"}\n"

    header = "type = fancymenu_layout\n"
    meta = block("layout-meta", dict(identifier="title_screen", is_enabled="true", layout_index=0,
                                    widget_identifier_revision=2, render_custom_elements_behind_vanilla="false"))
    background = block("menu_background", dict(background_type="image", instance_identifier="wintertown_snow_town",
                                               source=assets+"snow-town.png", parallax="false"))
    crop = block("customization", dict(action="backgroundoptions", keepaspectratio="true"))
    logo = block("element", dict(element_type="image", instance_identifier="wintertown_wordmark",
                                 source=assets+"wordmark.png", anchor_point="mid-centered",
                                 x=-110, y=-113, width=220, height=44))
    rows = (("mc_titlescreen_singleplayer_button",-96,-57,192),
            ("mc_titlescreen_multiplayer_button",-96,-33,192),
            ("mc_titlescreen_options_button",-96,-9,192),
            ("titlescreen_mods_button",-96,15,192),
            ("mc_titlescreen_quit_button",-96,39,192),
            ("mc_titlescreen_language_button",-96,67,94),
            ("mc_titlescreen_accessibility_button",2,67,94))
    buttons = []
    for identifier, x, y, width in rows:
        prefix = "main" if width == 192 else "tool"
        buttons.append(block("element", dict(
            element_type="vanilla_button", instance_identifier=identifier, anchor_point="mid-centered",
            x=x, y=y, width=width, height=20, backgroundnormal=assets+prefix+"-normal.png",
            backgroundhovered=assets+prefix+"-focus.png", backgroundinactive=assets+prefix+"-disabled.png",
            label_base_color="#F4F9FF", label_hover_color="#FFDB93", label_shadow="false")))
    for identifier in ("minecraft_logo_widget", "minecraft_splash_widget", "mc_titlescreen_realms_button"):
        buttons.append(block("element", dict(element_type="vanilla_button", instance_identifier=identifier,
                                             is_hidden="true", anchor_point="vanilla")))
    return "\n".join((header, meta, background, crop, logo, *buttons))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--font", type=Path, required=True)
    args = parser.parse_args()
    build(args.output, str(args.font))
    config = args.output.parent
    (config/"customization").mkdir(exist_ok=True)
    (config/"customization"/"wintertown_title.txt").write_text(layout(), "utf-8", newline="\n")
