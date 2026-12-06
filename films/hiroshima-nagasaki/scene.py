"""TWO CITIES: Hiroshima and Nagasaki, August 1945. About 2 minutes.

One camera over one slate board. A period map of western Japan sits in the middle; the clusters hang
around it on the board:
  east (right, upper)   cold open: the date, the Enola Gay, the Hiroshima cloud, the title
  north (above map)     the secret: Manhattan Project file, 130,000, Trinity, the Potsdam Declaration
  east (right, lower)   Hiroshima: Little Boy, 3,000 degrees, the ruins, 140,000
  west (left)           Nagasaki: Bockscar, the Kokura-to-Nagasaki route, the cloud, 70,000
  south (below map)     surrender and the close: the broadcast, the Missouri, the Dome, HIBAKUSHA, the Nobel card

Every time comes from the voiceover (doc.L / doc.E / doc.W), so a new voice re-times the whole film.
World units are 4K pixels at zoom 1.
"""
import skia

from engine import (HILITE, MUSTARD, RED, RUST, WHITE, BigText, Card, Counter, Film, GeoMap, Item, MapPin,
                    PaperDoc, PenMark, Print, RegionFill, Route, Stamp, StringLine, XMarker, ramp)

K = 120000                         # map scale: sheet about 19,900 x 13,900 world px
LBL = dict(size=4.2, label_size=270)
CREAM = (239, 230, 212)
DARK = (30, 26, 22)

# cluster centres
EX, EY = 16000, -2600              # cold open (east)
NX, NY = 0, -11600                 # the secret (north)
HX, HY = 16000, 6200               # Hiroshima (east, lower)
WX, WY = -15800, 1200              # Nagasaki (west)
SX, SY = 0, 12600                  # surrender and close (south)


class Flash(Item):
    """A white flash over the whole frame: rises fast, decays slowly."""
    z = 300

    def __init__(self, t_in, peak=0.95, decay=1.6):
        super().__init__(t_in, t_in + decay)
        self.peak, self.decay = peak, decay

    def visible(self, t):
        return self.t_in - 0.01 <= t <= self.t_in + 0.15 + self.decay

    def draw(self, c, res, t):
        up = ramp(t, self.t_in, 0.12)
        down = 1 - ramp(t, self.t_in + 0.12, self.decay)
        a = self.peak * up * down
        if a > 0:
            v = res.view
            c.drawRect(skia.Rect.MakeLTRB(v.left() - 4000, v.top() - 4000, v.right() + 4000, v.bottom() + 4000),
                       _paint((255, 252, 245), a))


def _paint(rgb, a):
    p = skia.Paint(AntiAlias=True)
    p.setColor(skia.Color(*rgb, int(255 * max(0.0, min(1.0, a)))))
    return p


def build_film(doc):
    L, E, W = doc.L, doc.E, doc.W
    res = doc.res()
    film = Film(doc.duration, fps=30, look="slate")
    cam, foc, cue, shot = film.cam, film.focus, film.cue, film.shot

    jp = film.add(GeoMap(doc.map("japan"), K, look="period"))
    hiro, koku, naga = jp.place("Hiroshima"), jp.place("Kokura"), jp.place("Nagasaki")

    # ============================================================ COLD OPEN (1-4)
    film.add(BigText("AUGUST 6, 1945", EX, EY - 3600, 620, L(1) - 0.1, t_out=E(3), type_on=0.6,
                     bar=HILITE, bar_h=0.92, rgb=DARK, shadow=False))
    film.add(BigText("8:15 A.M.", EX, EY - 2700, 440, W(1, "fifteen") - 0.1, t_out=E(3), rgb=CREAM))
    film.add(XMarker(*hiro, "HIROSHIMA", t_in=W(1, "Hiroshima"), side="right", **LBL))

    enola = film.add(Print("P01", EX - 2300, EY + 300, 1900, rot=-1.6, t_in=L(2) + 0.05,
                           label="ENOLA GAY", label_t=W(2, "bomber")))
    cloud_h = film.add(Print("P02", EX + 1500, EY + 600, 2500, rot=1.2, t_in=W(3, "drop") - 0.2))
    film.add(StringLine(hiro, (EX - 3150, EY - 800), t_in=L(2) + 0.25, dur=0.8, sag=0.03, width=16, persist=True))
    film.add(Flash(W(3, "light") - 0.05))
    film.shake(W(3, "light"), 26, 0.9)
    cue("boom", W(3, "light") - 0.05, 0.9)

    title_t = E(4) + 0.4
    film.add(BigText("TWO CITIES", EX, EY - 3300, 900, title_t, rgb=(244, 240, 232), hit=None))
    film.add(PenMark("ellipse", EX, EY - 3600, 6800, 1500, t_in=title_t + 0.35, dur=0.8, width=26, seed=4, rot=-2, rgb=(236, 230, 220)))
    cue("boom", title_t, 0.5)

    shot(0.0, EX, EY - 3250, 0.82, -1.0, radius=2600, strength=0.4)
    shot(W(1, "fifteen") + 0.3, EX, EY - 3150, 0.8, -0.6, radius=2600, strength=0.4)
    shot(W(1, "Hiroshima") + 0.4, 9000, -1800, 0.3, 0.0, radius=7000, strength=0.25)     # pull back: pin and date
    shot(L(2) + 0.8, EX - 2300, EY + 400, 0.78, -0.8, radius=1700)
    shot(E(2), EX - 2000, EY + 400, 0.76, -0.5, radius=1800)
    shot(W(3, "drop") + 0.3, EX + 1500, EY + 500, 0.85, 0.3, radius=1700)
    shot(E(3) + 0.1, EX + 1500, EY + 400, 0.8, 0.5, radius=1800)
    shot(L(4) + 0.4, EX + 1400, EY + 200, 0.72, 0.6, radius=1900)
    shot(E(4) + 0.3, EX, EY - 1200, 0.5, 0.0, radius=3600, strength=0.45)
    shot(title_t + 0.3, EX, EY - 2600, 0.5, -0.2, radius=4200, strength=0.45)
    shot(L(5) + 0.1, EX, EY - 2500, 0.48, 0.0, radius=4200, strength=0.45)

    # ============================================================ THE SECRET (5-9)
    cue("riser", L(5) - 1.2, 0.45, dur=1.1)
    fileC = film.add(Card(NX - 6800, NY - 400, 4200, 1700, W(5, "secret") - 0.3, title="MANHATTAN ENGINEER DISTRICT",
                          lines=("U.S. ARMY CORPS OF ENGINEERS", "ESTABLISHED 1942"), rgb=(226, 214, 186), text_rgb=DARK,
                          accent=RED, rot=-1.5, title_size=200, body_size=150))
    film.add(Stamp("TOP SECRET", NX - 6600, NY - 300, size=360, rot=-8, t_in=W(5, "Manhattan") - 0.1))
    film.add(Counter(NX - 6800, NY + 2900, 820, 130000, W(6, "thirty") - 0.3, dur=1.2, caption="WORKERS AT ITS PEAK"))
    trin = film.add(Print("P03", NX, NY - 200, 3000, rot=1.0, t_in=W(7, "July") - 0.1, label="TRINITY · JULY 16, 1945",
                          label_t=W(7, "tested")))
    pots = film.add(PaperDoc(NX + 6800, NY, 2600, 3400, rot=-1.2, t_in=W(8, "Allies") - 0.3, rows=16, sentence_row=11, sentence_size=104,
                             header=(("PROCLAMATION DEFINING TERMS", 120, "serif"), ("FOR JAPANESE SURRENDER", 120, "serif"),
                                     ("POTSDAM · JULY 26, 1945", 80, "mono")),
                             sentence="The alternative for Japan is prompt and utter destruction."))
    spans = pots.phrase_spans(res, "prompt and utter destruction.")
    for k, ((hx, hy), hw) in enumerate(spans):
        film.add(PenMark("highlight", hx, hy - 28, hw + 50, 0, t_in=W(8, "prompt") - 0.25 + 0.3 * k, dur=0.4, width=115, rot=-1.2, seed=7 + k))
    film.add(BigText("RECREATION", NX + 6800, NY + 2050, 110, W(8, "Allies"), rgb=(200, 196, 188), grunge=False, shadow=False))
    film.add(StringLine((NX + 6800, NY + 1700), hiro, t_in=L(9) + 0.2, dur=1.3, sag=0.03, width=22, persist=True))

    shot(L(5) + 1.1, NX - 4500, NY + 1000, 0.45, 0.0, radius=4000, strength=0.35)      # whip north
    shot(W(5, "Manhattan") + 0.2, NX - 6700, NY - 300, 0.8, -0.8, radius=1900)
    shot(E(5), NX - 6700, NY + 200, 0.72, -0.5, radius=2000)
    shot(W(6, "thirty") + 0.1, NX - 6800, NY + 2600, 0.8, -0.2, radius=1800)
    shot(E(6) + 0.1, NX - 6600, NY + 2400, 0.75, 0.0, radius=1900)
    shot(W(7, "July") + 0.4, NX, NY - 200, 0.82, 0.4, radius=1800)
    shot(E(7) + 0.1, NX + 100, NY, 0.78, 0.6, radius=1900)
    shot(W(8, "Allies") + 0.3, NX + 6800, NY, 0.7, -0.4, radius=2000)
    hx0, hy0 = spans[0][0]
    shot(W(8, "prompt"), hx0 + 500, hy0 + 80, 1.0, -0.8, radius=1400)
    shot(E(8) + 0.1, hx0 + 560, hy0 + 120, 1.04, -1.0, radius=1400)
    shot(L(9) + 0.6, 3000, -5200, 0.21, 0.0, radius=9000, strength=0.25)               # the string races south to Hiroshima
    shot(E(9) + 0.4, 2000, -1800, 0.3, 0.0, radius=8000, strength=0.25)

    # ============================================================ HIROSHIMA (10-13)
    film.add(StringLine(hiro, (HX - 4000, HY - 1800), t_in=L(10) + 0.1, dur=0.9, sag=0.03, width=18))
    boy = film.add(Print("P04", HX - 2600, HY, 2100, rot=-1.4, t_in=W(10, "Little") - 0.2, label="LITTLE BOY",
                         label_t=W(10, "Little") + 0.2))
    film.add(BigText("600 M", HX - 2600, HY - 1700, 420, W(10, "six") - 0.1, rgb=CREAM, bar=RED, bar_h=0.42))
    film.add(Counter(HX - 2600, HY + 2350, 640, 3000, W(11, "three") - 0.2, dur=1.0, suffix=" °C", caption="AT THE GROUND, NEAR THE CENTRE"))
    ruins = film.add(Print("P05", HX + 1700, HY, 2700, rot=1.2, t_in=L(12) - 0.1, label="HIROSHIMA, AUGUST 1945",
                           label_t=W(12, "flattened")))
    (rx, ry) = doc.on(ruins, 0.5, 0.5)
    film.add(PenMark("ellipse", rx, ry, 1500, 1500, t_in=W(12, "mile") - 0.1, dur=0.6, width=24, seed=11, rot=0, rgb=(236, 230, 220)))
    pano = film.add(Print("P06", HX - 400, HY + 4700, 7200, rot=-0.4, t_in=L(13) - 0.2))
    film.add(Counter(HX - 400, HY + 6900, 860, 140000, W(13, "hundred") - 0.4, dur=1.3, prefix="~", caption="DEAD BY THE END OF 1945"))
    for k in range(3):
        cue("heartbeat", E(13) - 0.2 + k * 0.95, 0.45)

    shot(L(10) + 0.5, HX - 2600, HY - 300, 0.62, -0.4, radius=2000)
    shot(W(10, "six") + 0.2, HX - 2600, HY - 900, 0.72, -0.6, radius=1900)
    shot(W(11, "three") + 0.1, HX - 2600, HY + 1700, 0.72, -0.2, radius=1900)
    shot(E(11) + 0.1, HX - 2400, HY + 1900, 0.68, 0.0, radius=2000)
    shot(L(12) + 0.4, HX + 1700, HY, 0.78, 0.5, radius=1900)
    shot(E(12) + 0.1, HX + 1700, HY + 100, 0.82, 0.6, radius=1800)
    shot(L(13) + 0.4, HX - 400, HY + 5200, 0.48, 0.0, radius=3800, strength=0.45)
    shot(W(13, "hundred") + 0.3, HX - 400, HY + 6200, 0.55, -0.2, radius=3200, strength=0.5)
    shot(E(13) + 0.6, HX - 400, HY + 6000, 0.5, -0.3, radius=3400, strength=0.5)

    # ============================================================ NAGASAKI (14-18)
    cue("riser", L(14) - 1.2, 0.45, dur=1.1)
    film.add(BigText("AUGUST 8 · USSR DECLARES WAR", -2000, -5300, 380, W(14, "Soviet") - 0.1,
                     rgb=DARK, bar=HILITE, bar_h=0.92, shadow=False, t_out=E(15)))
    film.add(XMarker(*koku, "KOKURA", t_in=W(15, "Kokura") - 0.1, side="left", **LBL))
    bock = film.add(Print("P07", WX, WY - 3700, 2900, rot=-1.2, t_in=W(15, "second") - 0.2, label="BOCKSCAR",
                          label_t=W(15, "bomber")))
    film.add(StringLine(koku, (WX + 1450, WY - 3000), t_in=W(15, "Kokura"), dur=0.8, sag=0.03, width=16))
    film.add(Stamp("TARGET HIDDEN", koku[0] + 200, koku[1] - 900, size=240, rot=-6, t_in=W(16, "hid") - 0.05))
    film.add(Route(koku, naga, t_in=W(16, "turned") - 0.2, dur=1.3, bend=-0.3, width=55))
    film.add(XMarker(*naga, "NAGASAKI", t_in=W(16, "Nagasaki") - 0.1, side="right", **LBL))
    cloud_n = film.add(Print("P08", WX, WY + 1100, 2400, rot=1.0, t_in=W(17, "eleven") - 0.2, label="AUGUST 9, 1945 · 11:02 A.M.",
                             label_t=W(17, "eleven") + 0.1))
    film.add(StringLine(naga, (WX + 1200, WY - 200), t_in=W(17, "eleven"), dur=0.8, sag=0.03, width=16, persist=True))
    film.add(BigText("FAT MAN", WX, WY - 1650, 380, W(17, "Fat") - 0.1, rgb=CREAM, bar=RED, bar_h=0.42))
    film.shake(W(17, "exploded"), 20, 0.7)
    cue("boom", W(17, "exploded"), 0.7)
    film.add(Counter(WX, WY + 4100, 860, 70000, W(18, "seventy") - 0.3, dur=1.2, prefix="~", caption="DEAD BY THE END OF 1945"))

    shot(L(14) + 0.5, -2000, -4200, 0.36, 0.0, radius=5500, strength=0.3)
    shot(W(15, "second") + 0.2, WX + 800, WY - 3500, 0.55, -0.4, radius=2600)
    shot(W(15, "Kokura") + 0.3, -6500, -1200, 0.36, -0.2, radius=5000, strength=0.35)
    shot(W(16, "hid"), koku[0] - 900, koku[1] - 400, 0.42, 0.0, radius=3000)
    shot(W(16, "south") + 0.2, -3200, 1600, 0.5, 0.2, radius=3000, strength=0.4)
    shot(E(16) + 0.1, naga[0] - 300, naga[1], 0.55, 0.2, radius=2600, strength=0.45)
    shot(W(17, "eleven") + 0.3, WX + 200, WY + 700, 0.66, 0.6, radius=2200)
    shot(E(17), WX, WY + 600, 0.7, 0.8, radius=2000)
    shot(W(18, "seventy") + 0.2, WX, WY + 3400, 0.66, 0.2, radius=2200)
    shot(E(18) + 0.6, WX, WY + 3200, 0.62, 0.0, radius=2300)

    # ============================================================ SURRENDER (19-20)
    radio = film.add(Print("P09", SX - 7600, SY - 300, 3000, rot=-1.0, t_in=W(19, "fifteenth") - 0.2,
                           label="AUGUST 15, 1945", label_t=W(19, "radio")))
    miss = film.add(Print("P10", SX - 2600, SY - 300, 3200, rot=1.2, t_in=W(20, "September") - 0.2,
                          label="USS MISSOURI · SEPT. 2, 1945", label_t=W(20, "Missouri")))
    film.add(Stamp("SURRENDER", SX - 2500, SY + 200, size=380, rot=-7, t_in=W(20, "signed") - 0.1))

    shot(L(19) + 0.4, -6500, 6500, 0.3, 0.0, radius=7000, strength=0.3)               # whip south past the map
    shot(W(19, "fifteenth") + 0.3, SX - 7600, SY - 300, 0.72, -0.5, radius=2000)
    shot(E(19), SX - 7500, SY - 200, 0.76, -0.3, radius=2000)
    shot(W(20, "September") + 0.2, SX - 2600, SY - 300, 0.72, 0.4, radius=2100)
    shot(E(20) + 0.5, SX - 2600, SY - 200, 0.78, 0.6, radius=2000)

    # ============================================================ CLOSE (21-24)
    dome = film.add(Print("P11", SX + 2900, SY - 300, 3200, rot=-1.0, t_in=L(21) - 0.1,
                          label="HIROSHIMA PEACE MEMORIAL", label_t=W(21, "dome")))
    film.add(StringLine(hiro, (SX + 2900, SY - 1500), t_in=W(21, "Hiroshima"), dur=1.1, sag=0.03, width=18, persist=True))
    film.add(BigText("HIBAKUSHA", SX + 2900, SY + 2700, 620, L(22) + 0.05, rgb=DARK, bar=HILITE, bar_h=0.92,
                     shadow=False))
    film.add(Card(SX + 8800, SY - 200, 3600, 2000, W(23, "Nobel") - 0.3, title="NIHON HIDANKYO",
                  lines=("NOBEL PEACE PRIZE 2024",), rgb=(236, 230, 214), text_rgb=DARK, accent=RED,
                  rot=1.0, title_size=300, body_size=200))

    shot(L(21) + 0.5, SX + 2900, SY - 300, 0.66, -0.4, radius=2200)
    shot(E(21), SX + 2900, SY - 200, 0.72, -0.2, radius=2100)
    shot(L(22) + 0.4, SX + 2900, SY + 2300, 0.8, 0.0, radius=1900)
    shot(E(22) + 0.2, SX + 3000, SY + 2200, 0.78, 0.2, radius=2000)
    shot(W(23, "Nobel") + 0.2, SX + 8800, SY - 200, 0.72, 0.5, radius=2100)
    shot(E(23), SX + 8800, SY - 100, 0.76, 0.6, radius=2000)
    # final pull-back: both clouds, both cities, the whole board
    shot(W(24, "cities"), 1000, 1200, 0.15, 0.0, radius=16000, strength=0.15)
    cam(film.duration, 1000, 800, 0.1, 0.0)
    foc(film.duration, 1000, 800, 30000, 0.05)

    film.fade_in, film.fade_out = 0.9, 2.4
    return film
