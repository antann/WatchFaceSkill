# Example config: the "Night Mountains" watch face (Amazfit Active 2, 466 x 466), three variants:
# dark panels behind the texts, analog hands, and panels + all five animations.
# A model to copy from, not a file to run here: its image and project are in the repository
# (examples/night-mountains). Same rules as any config: executed inside the generator module
# (colours, veils and W are available), paths relative to the config file.

IMAGE = "source.png"
PROJECT = "NightMountains"
PREVIEWS = "previews/NightMountains"
TARGET = "active2"
DEVICE = "Amazfit Active 2"

# source.png is a full square picture: central square crop.
IMAGE_CENTER = (500, 500)
IMAGE_RADIUS = 500

PANEL = dict(color=(6, 10, 30), alpha=0.62, radius=18, border=(255, 214, 120, 150), width=1.5)

STYLES = {
    "time": dict(size=80, fill=CREAM, stroke=2, stroke_fill=(40, 24, 0, 255),
                 glow=(0, 0, 0), glow_alpha=160, glow_r=1, glow_spread=0),
    "seconds": dict(size=34, fill=LIGHT_GOLD, stroke=0, stroke_fill=None, spacing=6),
    "info": dict(size=30, fill=CREAM, stroke=0, stroke_fill=None, spacing=8),
    "aod_time": dict(size=96, fill=(0, 0, 0, 0), stroke=2, stroke_fill=(255, 214, 120, 255),
                     outline_only=True),
    "aod_date": dict(size=32, fill=(200, 200, 200, 255), stroke=0, stroke_fill=None, spacing=8),
}

DEFAULT_VARIANT = "panels"

TOP = dict(PANEL, box=(100, 58, 366, 128))
MIDDLE = dict(PANEL, box=(118, 140, 348, 180))
BOTTOM = dict(PANEL, box=(114, 380, 352, 426))

PANELS = dict(
    title="Panels",
    time=("time", (W // 2 - 4, 93)),
    seconds="seconds",
    weather=(36, (146, 160)),
    temperature=("info", (196, 160)),
    date=("info", (290, 160)),
    heart=("info", (176, 403)),
    steps=("info", (290, 403)),
    veils=[TOP, MIDDLE, BOTTOM],
    aod_time=("aod_time", (W // 2, 200)),
    aod_date=("aod_date", (W // 2, 270)),
    aod_decoration=dict(shape="star", center=(W // 2, 120)),
)

ANIMATIONS = dict(
    snowfall=dict(frames=24, fps=12, flakes=60, fall=80),
    flame=dict(center=(280, 312), box=(258, 282, 302, 336), fps=12),
    twinkle_lights=dict(zone=(310, 200, 400, 372), threshold=120, contrast=20, fps=6),
    window_glow=dict(lights=[((167, 327), 12), ((218, 327), 12)], fps=10),
    zzz=dict(start=(232, 244), end=(266, 192), sizes=(10, 20), fps=8),
)

VARIANTS = {
    "panels": PANELS,
    "analog": dict(
        title="Analog",
        date=("info", (W // 2, 160)),
        steps=("info", (W // 2, 403)),
        veils=[dict(PANEL, box=(170, 140, 296, 180)), dict(PANEL, box=(160, 380, 306, 426))],
        hands=True,
        aod_date=("aod_date", (W // 2, 300)),
    ),
    "animated": dict(PANELS, title="Animated", **ANIMATIONS),
}
