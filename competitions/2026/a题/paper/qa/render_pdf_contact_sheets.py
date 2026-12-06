from pathlib import Path

import fitz
from PIL import Image, ImageDraw, ImageOps


ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "build" / "main.pdf"
PAGE_DIR = Path(__file__).resolve().parent / "rendered-mupdf"
SHEET_DIR = Path(__file__).resolve().parent / "contact-sheets"


def main() -> None:
    PAGE_DIR.mkdir(parents=True, exist_ok=True)
    SHEET_DIR.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(PDF)
    page_paths: list[Path] = []
    for i, page in enumerate(doc, start=1):
        pix = page.get_pixmap(matrix=fitz.Matrix(1.6, 1.6), alpha=False)
        path = PAGE_DIR / f"page-{i:02d}.png"
        pix.save(path)
        page_paths.append(path)

    thumb_w, thumb_h = 318, 450
    cols, rows = 3, 3
    margin, label_h = 18, 25
    for batch, start in enumerate(range(0, len(page_paths), cols * rows), start=1):
        canvas = Image.new(
            "RGB",
            (cols * (thumb_w + margin) + margin, rows * (thumb_h + label_h + margin) + margin),
            "#d9dee7",
        )
        draw = ImageDraw.Draw(canvas)
        for slot, path in enumerate(page_paths[start : start + cols * rows]):
            image = Image.open(path).convert("RGB")
            image.thumbnail((thumb_w, thumb_h), Image.Resampling.LANCZOS)
            image = ImageOps.expand(image, border=1, fill="#6b7280")
            row, col = divmod(slot, cols)
            x = margin + col * (thumb_w + margin)
            y = margin + row * (thumb_h + label_h + margin)
            canvas.paste(image, (x, y + label_h))
            draw.text((x, y + 4), f"Page {start + slot + 1}", fill="#111827")
        canvas.save(SHEET_DIR / f"contact-{batch:02d}.png")
    print(f"pages={len(page_paths)} sheets={(len(page_paths) + 8) // 9}")


if __name__ == "__main__":
    main()
