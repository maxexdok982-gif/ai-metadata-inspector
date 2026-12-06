import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"

SOFTWARE_NAMES = [
    "Apache OpenOffice",
    "ONLYOFFICE",
    "WPS Office",
    "Apple Pages",
    "Apple Numbers",
    "Apple Keynote",
    "Pandoc",
    "Quarto",
    "Microsoft Word",
    "Microsoft Excel",
    "Microsoft PowerPoint",
    "Adobe Acrobat",
    "Adobe InDesign",
    "Canva",
    "Figma",
    "PDF24",
    "wkhtmltopdf",
    "WeasyPrint",
    "LibreOffice Writer",
    "LibreOffice Calc",
]


def update_database(filename, names, prefix):

    path = SHARED / filename

    data = json.loads(path.read_text(encoding="utf-8-sig"))

    # Поддерживаем обе структуры JSON.
    if isinstance(data, dict):
        markers = data.get("markers")

    elif isinstance(data, list):
        markers = data

    else:
        raise TypeError(f"Unsupported marker schema: {filename}")

    if not isinstance(markers, list):
        raise TypeError(f"Invalid markers list: {filename}")

    # Сохраняем резервную копию.
    backup = path.with_suffix(".json.bak")

    if not backup.exists():
        backup.write_bytes(path.read_bytes())

    existing_ids = {item["id"] for item in markers}

    existing_names = {str(item.get("name", "")).casefold() for item in markers}

    number = 100
    added = 0

    for name in names:
        if name.casefold() in existing_names:
            continue

        marker_id = f"{prefix}{number:03d}"

        while marker_id in existing_ids:
            number += 1

            marker_id = f"{prefix}{number:03d}"

        markers.append(
            {
                "id": marker_id,
                "name": name,
                "patterns": [name.casefold()],
            }
        )

        existing_ids.add(marker_id)
        existing_names.add(name.casefold())

        added += 1
        number += 1

    if isinstance(data, dict):
        data["markers"] = markers

        if added:
            data["version"] = "1.1.0"

    if added:
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    print(f"{filename}: added {added} markers, total {len(markers)}")


if __name__ == "__main__":
    AI_NAMES = [
        "Microsoft Designer",
        "Ideogram",
        "FLUX.1",
        "Adobe Generative Fill",
        "Google ImageFX",
        "NovelAI",
        "InvokeAI",
        "Fooocus",
        "DreamStudio",
        "DALL-E 3",
        "GPT Image",
        "Google Veo",
        "OpenAI Sora",
        "Kling AI",
        "Pika Labs",
        "Runway Gen-3",
        "Runway Gen-4",
    ]

    update_database("ai_markers.json", AI_NAMES, "AI")

    update_database("software_markers.json", SOFTWARE_NAMES, "SW")
