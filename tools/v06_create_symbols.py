"""Vector glyphs shared by the Create assembly drawings and detail sections."""
from functools import lru_cache
from math import cos, sin, pi, hypot

from PIL import Image, ImageDraw, ImageFont

INK = "#142f43"
MUTED = "#4e6979"
BRASS = "#e4a22f"
TEAL = "#108678"
BLUE = "#1175bf"
FIRE = "#db5428"
VIOLET = "#75549d"
PALE = "#edf3f6"
WHITE = "#ffffff"


def shift(p, v, amount=1):
    return p[0]+v[0]*amount, p[1]+v[1]*amount


def unit(v):
    n = hypot(*v)
    return (v[0]/n, v[1]/n) if n else (0, 0)


def ellipse(p, a, b, r=1, n=48):
    return [shift(shift(p, a, r*cos(2*pi*i/n)), b, r*sin(2*pi*i/n)) for i in range(n)]


class Sheet:
    """Coordinates in final pixels. Downsample once to keep fine strokes readable."""
    def __init__(self, font, size=(2200, 1460)):
        self.font = str(font)
        self.size = size
        self.image = Image.new("RGB", tuple(x*2 for x in size), "#eaf0f3")
        self.draw = ImageDraw.Draw(self.image)

    def save(self, path):
        self.image.resize(self.size, Image.Resampling.LANCZOS).save(path)

    @staticmethod
    def scale(p):
        return tuple(round(x*2) for x in p)

    @lru_cache(maxsize=40)
    def face(self, size):
        return ImageFont.truetype(self.font, size*2)

    def text(self, p, text, size=25, color=INK, anchor="lm", bold=False):
        self.draw.text(self.scale(p), text, font=self.face(size), fill=color,
                       anchor=anchor, stroke_width=int(bold), stroke_fill=color)

    def box(self, p, w, h, color, border=None, radius=0, width=1):
        x, y = p
        self.draw.rounded_rectangle(self.scale((x-w/2, y-h/2, x+w/2, y+h/2)),
                                    radius=round(radius*2), fill=color, outline=border,
                                    width=max(1, round(width*2)))

    def line(self, pts, color=INK, width=2):
        self.draw.line([self.scale(p) for p in pts], fill=color,
                       width=max(1, round(width*2)), joint="curve")

    def poly(self, pts, color, edge=INK, width=1.4):
        self.draw.polygon([self.scale(p) for p in pts], fill=color)
        if edge:
            self.line([*pts, pts[0]], edge, width)

    def dot(self, p, r, color, edge=None, width=1.5):
        x, y = p
        self.draw.ellipse(self.scale((x-r, y-r, x+r, y+r)), fill=color,
                          outline=edge, width=max(1, round(width*2)))

    def arrow(self, start, end, color, width=4, border=None):
        v = unit((end[0]-start[0], end[1]-start[1]))
        n = (-v[1], v[0])
        head = min(width*2.4, hypot(end[0]-start[0], end[1]-start[1])*.45)
        q = shift(end, v, -head)
        points = [shift(start, n, width/2), shift(q, n, width/2), shift(q, n, head*.66),
                  end, shift(q, n, -head*.66), shift(q, n, -width/2), shift(start, n, -width/2)]
        self.poly(points, color, border, max(1, width*.18))

    def rod(self, a, b, w, color=BRASS):
        self.line([a, b], INK, w+3)
        self.line([a, b], color, w)
        self.line([a, b], "#ffe5a2", max(1, w*.22))

    def wheel(self, p, a, b, kind="water", depth=(0, 0)):
        """Draw a wheel in the plane spanned by a and b, with an extruded back rim."""
        r = max(hypot(*a), hypot(*b))
        side = shift(p, depth, -1)
        if any(depth):
            self.poly(ellipse(side, a, b), "#526a79")
            for t in range(0, 48, 4):
                q = ellipse(p, a, b)[t]
                self.line([shift(q, depth, -1), q], INK, max(1, .035*r))
        if kind == "water":
            self.poly(ellipse(p, a, b), "#a66521")
            self.poly(ellipse(p, a, b, .87), "#f5d28a")
            self.poly(ellipse(p, a, b, .77), "#e1f5fe")
            for q in ellipse(p, a, b, .86, 10):
                self.rod(p, q, max(2, .07*r))
            for q in ellipse(p, a, b, 1, 20):
                self.dot(q, .038*r, "#f8ce78", INK, 1)
        else:
            n = 64 if kind == "crusher" else 40
            rim = [shift(shift(p, a, (.88 if j%4 < 2 else 1)*cos(2*pi*j/n)),
                         b, (.88 if j%4 < 2 else 1)*sin(2*pi*j/n)) for j in range(n)]
            color = {"saw": "#d5e1e8", "gear": BRASS, "crusher": "#487581"}[kind]
            self.poly(rim, color, INK, max(1.2, r*.028))
            self.poly(ellipse(p, a, b, .72), "#9bc7cf" if kind == "crusher" else "#fff0bf")
            for q in ellipse(p, a, b, .51, 6):
                self.dot(q, .078*r, INK)
        self.poly(ellipse(p, a, b, .27), INK)
        self.poly(ellipse(p, a, b, .16), BRASS, None)

    def tool(self, p, size, facing, kind):
        """Piston with a two-finger gripper, flat die or mixer whisk."""
        v = unit(facing)
        n = (-v[1], v[0])
        def pt(x, y):
            return shift(shift(p, v, size*y), n, size*x)
        def rect(x, y, w, h, color):
            self.poly([pt(x+w*i, y+h*j) for i, j in [(-1,-1), (1,-1), (1,1), (-1,1)]], color)
        rect(0, .52, .09, .56, "#a7bfc8")
        rect(0, 0, .39, .33, TEAL)
        rect(0, -.26, .43, .085, INK)
        self.dot(p, size*.135, "#f8cd6e", INK)
        if kind == "deployer":
            rect(0, .91, .29, .13, BRASS)
            for s in (-1, 1):
                rect(.215*s, 1.13, .076, .17, "#ffdb83")
                rect(.16*s, 1.27, .12, .058, "#ffdb83")
        elif kind == "mechanical_press":
            rect(0, .91, .34, .15, "#8ca6b6")
            rect(0, 1.1, .5, .085, INK)
        else:
            for i in (-1, 1):
                self.line([pt(0, .55), pt(i*.32, .82), pt(i*.19, 1.24), pt(0, 1.3)],
                          INK, max(2, size*.055))

    def steam(self, p, w, h):
        """Metal jacket, riveted bands, boiler gauge and inspection window."""
        x, y = p
        ry = w*.18
        self.box(p, w, h, "#7998ae", INK, w*.09, 2)
        self.poly(ellipse((x, y+h/2-ry*.4), (w/2, 0), (0, ry*.55)), "#557e97")
        self.box((x-w*.24, y), .17*w, h*.86, "#b6d3dc")
        for dy in (-.33, .30):
            self.box((x, y+dy*h), w*1.05, h*.10, "#39596f", INK, 3)
            for dx in (-.4, -.23, .23, .4):
                self.dot((x+dx*w, y+dy*h), .018*w, WHITE)
        self.poly(ellipse((x, y-h/2), (w/2, 0), (0, ry)), "#c3d8e2")
        self.poly(ellipse((x, y-h/2), (.39*w, 0), (0, ry*.68)), "#7197af")
        self.box((x+.28*w, y), w*.11, h*.45, WHITE, INK, 4)
        self.box((x+.28*w, y+.065*h), w*.075, h*.28, BLUE)
        self.dot(p, .16*w, WHITE, INK, 2)
        self.line([p, (x+.08*w, y-.09*w)], FIRE, max(2, w*.025))
        self.dot(p, w*.027, INK)

    def burner(self, p, s):
        x, y = p
        self.box(p, s*.9, s*.85, "#743931", INK, s*.09)
        for i in (-1, 1):
            self.box((x, y+i*s*.37), s, .12*s, INK)
        self.poly([(x+s*i, y+s*j) for i, j in [(-.26,.08), (-.2,-.23), (-.09,-.08),
                   (.02,-.43), (.27,.06), (.18,.24), (0,.3), (-.2,.24)]], "#ff7937", None)
        self.dot((x, y+s*.115), .12*s, "#ffe385")

    def pump(self, p, direction, size):
        v = unit(direction)
        self.dot(p, size*.52, "#77cbea", INK, 2)
        self.dot(p, size*.4, BLUE, INK, 1)
        self.arrow(shift(p, v, -size*.39), shift(p, v, size*.43), WHITE, size*.16)

    def piston(self, p, q, size):
        self.rod(p, q, size*.16, "#e7783c")
        self.box(p, size*.61, size*.58, FIRE, INK, size*.1)
        self.dot(p, .18*size, "#ffdb8b", INK)
        self.dot(q, .17*size, BRASS, INK)
        self.dot(q, .07*size, INK)

    def package(self, p, s, frog=False):
        x, y = p
        if frog:
            self.box(p, s, s*.66, "#64bb83", INK, .23*s)
            for dx in (-.28, .28):
                q = (x+dx*s, y-.28*s)
                self.dot(q, .2*s, "#98da89", INK)
                self.dot(q, .1*s, INK)
            self.box((x, y+.10*s), .76*s, .19*s, "#662f42", INK, .07*s)
            self.box((x, y+.16*s), .42*s, .08*s, "#ffa799", None, .03*s)
        else:
            self.box(p, s, .87*s, VIOLET, INK, s*.09)
            self.box(p, s*.68, .56*s, "#ffcd86", INK)
            self.box((x, y-.12*s), .13*s, .31*s, "#ad622d")
            self.line([(x-.34*s, y), (x+.34*s, y)], "#875324", max(1, s*.04))
