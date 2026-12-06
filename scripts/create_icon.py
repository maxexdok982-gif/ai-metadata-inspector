from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = ROOT / "app" / "gui" / "assets"
OUTPUT.mkdir(parents=True, exist_ok=True)

image = Image.new("RGBA", (256, 256))
draw = ImageDraw.Draw(image)

draw.rounded_rectangle((6, 6, 250, 250), radius=50, fill="#11151B")

draw.polygon(
    [
        (128, 32),
        (202, 58),
        (202, 124),
        (180, 180),
        (128, 224),
        (76, 180),
        (54, 124),
        (54, 58),
    ],
    fill="#1E3A5F",
    outline="#60A5FA",
    width=10,
)

draw.ellipse((80, 76, 152, 148), outline="#E5E7EB", width=14)

draw.line([(142, 140), (176, 174)], fill="#E5E7EB", width=16)

draw.line([(99, 112), (112, 124), (134, 98)], fill="#4ADE80", width=10, joint="curve")

image.save(OUTPUT / "app_icon.png")

image.save(
    OUTPUT / "app_icon.ico",
    sizes=[
        (16, 16),
        (32, 32),
        (48, 48),
        (64, 64),
        (128, 128),
        (256, 256),
    ],
)

print("Icon created:", OUTPUT / "app_icon.ico")
