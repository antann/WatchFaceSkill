# Config of the watch face "$NAME" ($DEVICE).
# Executed by watchface_generator.py inside its module: you can use the colours
# (CREAM, LIGHT_GOLD, GOLD, BROWN, NIGHT_BLUE, RED, WHITE, BLACK), the veils (DARK_VEIL,
# LIGHT_VEIL) and W. Every path is relative to this file.
#   python $GENERATOR --config $CONFIG --previews-only     # try
#   python $GENERATOR --config $CONFIG --variant digital   # apply

IMAGE = "$IMAGE"
PROJECT = "$PROJECT"
PREVIEWS = "$PREVIEWS"
TARGET = "$TARGET"
DEVICE = "$DEVICE"
W = $W
PREVIEW_SIZE = $PREVIEW

# Usable circle in the image ($MEASURE).
# Check it with: python $MEASURE_SCRIPT $IMAGE --check <png>
IMAGE_CENTER = $CENTER
IMAGE_RADIUS = $RADIUS

# Weekdays: default MON..SUN / 周一.. / 週一.. (week_en is used for every non-Chinese
# language). For another language, e.g. Italian:
# WEEKDAYS = dict(WEEKDAYS, en=["LUN", "MAR", "MER", "GIO", "VEN", "SAB", "DOM"])

# Steps icon: "footprint" (default) or "paw".
# STEPS_ICON = "paw"

# A style name says the colour of the TEXT:
#   light text -> on dark areas, with DARK_VEIL under it
#   dark text  -> on light areas, with LIGHT_VEIL under it
# Zepp minimum font size: 22 px. The date has no stroke or glow (they would widen the digits).
STYLES = {
    "time_light": dict(size=96, fill=CREAM, stroke=2, stroke_fill=(70, 38, 0, 255),
                       glow=(0, 0, 0), glow_alpha=200, glow_r=1, glow_spread=1),
    "time_dark": dict(size=96, fill=NIGHT_BLUE, stroke=0, stroke_fill=None,
                      glow=(255, 255, 255), glow_alpha=200, glow_r=1, glow_spread=0),
    "date_light": dict(size=36, fill=CREAM, stroke=0, stroke_fill=None, spacing=8),
    "date_dark": dict(size=36, fill=NIGHT_BLUE, stroke=0, stroke_fill=None, spacing=8),
    # AOD: black background, outlined time, few lit pixels (Zepp limit 10%)
    "aod_time": dict(size=96, fill=(0, 0, 0, 0), stroke=2, stroke_fill=(255, 214, 120, 255),
                     outline_only=True),
    "aod_date": dict(size=32, fill=(200, 200, 200, 255), stroke=0, stroke_fill=None, spacing=8),
}

DEFAULT_VARIANT = "digital"

# Starting positions: MOVE THEM after looking at the previews, putting time and date
# on plain areas of the image (sky, snow, wall), away from the top and bottom edges.
VARIANTS = {
    "digital": dict(
        title="Digital",
        time=("time_light", (W // 2, round(W * 0.24))),
        date=("date_light", (W // 2, round(W * 0.36))),
        veils=[dict(DARK_VEIL, center=(W // 2, round(W * 0.24)), radii=(140, 46)),
               dict(DARK_VEIL, center=(W // 2, round(W * 0.36)), radii=(80, 22))],
        aod_time=("aod_time", (W // 2, round(W * 0.43))),
        aod_date=("aod_date", (W // 2, round(W * 0.57))),
    ),
    "analog": dict(
        title="Analog",
        date=("date_light", (W // 2, round(W * 0.72))),
        veils=[dict(DARK_VEIL, center=(W // 2, round(W * 0.72)), radii=(80, 22))],
        hands=True,
        aod_date=("aod_date", (W // 2, round(W * 0.71))),
    ),
}
