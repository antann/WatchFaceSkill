# Minimal config used by the tests: every non-animated element, two variants.
IMAGE = "source.png"
PROJECT = "Mini"
IMAGE_CENTER = (300, 300)
IMAGE_RADIUS = 280

STYLES = {
    "time": dict(size=72, fill=CREAM, stroke=2, stroke_fill=(70, 38, 0, 255),
                 glow=(0, 0, 0), glow_alpha=200, glow_r=1, glow_spread=1),
    "small": dict(size=28, fill=CREAM, stroke=0, stroke_fill=None, spacing=6),
    "aod_time": dict(size=64, fill=(0, 0, 0, 0), stroke=2, stroke_fill=(255, 214, 120, 255),
                     outline_only=True),
    "aod_date": dict(size=26, fill=(200, 200, 200, 255), stroke=0, stroke_fill=None, spacing=8),
}

DEFAULT_VARIANT = "digital"

VARIANTS = {
    "digital": dict(
        title="Digital",
        time=("time", (W // 2, 120)),
        seconds="small",
        date=("small", (W // 2, 180)),
        heart=("small", (150, 300)),
        steps=("small", (316, 300)),
        weather=(40, (170, 360)),
        temperature=("small", (290, 360)),
        veils=[dict(DARK_VEIL, center=(W // 2, 120), radii=(130, 40)),
               dict(DARK_VEIL, box=(90, 280, 376, 384), radius=18, alpha=0.6,
                    border=(255, 214, 120, 160), width=1.5)],
        aod_time=("aod_time", (W // 2, 200)),
        aod_date=("aod_date", (W // 2, 270)),
        aod_decoration=dict(shape="star", center=(W // 2, 120)),
    ),
    "analog": dict(
        title="Analog",
        date=("small", (W // 2, 330)),
        veils=[dict(DARK_VEIL, center=(W // 2, 330), radii=(60, 18))],
        hands=True,
        steps=("small", (W // 2, 140)),
    ),
}
