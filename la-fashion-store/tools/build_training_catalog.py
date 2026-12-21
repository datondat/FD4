"""Create a balanced 200-item demo catalog from the supplied training images.

The source images are 28x28 grayscale Fashion-MNIST-like training samples.
This script preserves their aspect ratio, gently enlarges them on an ivory square
canvas for storefront display, and writes a CSV accepted by import_products.py.
"""
import argparse
import csv
import io
import random
import zipfile
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps


LABELS = [
    "Áo thun/áo kiểu", "Quần dài", "Áo chui đầu", "Váy", "Áo khoác",
    "Xăng-đan", "Áo sơ mi", "Giày thể thao", "Túi", "Bốt cổ ngắn",
]
BASE_PRICES = [119000, 189000, 239000, 279000, 329000, 159000, 219000, 389000, 249000, 459000]
PER_CLASS = 20
SEED = 20261221


def choose_samples(archive, prefix):
    samples = {label: [] for label in range(len(LABELS))}
    with archive.open(prefix + "train.csv") as raw:
        rows = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
        candidates = list(rows)
    random.Random(SEED).shuffle(candidates)
    for row in candidates:
        label = int(row["label"])
        if len(samples[label]) < PER_CLASS:
            samples[label].append(row["image_path"])
        if all(len(images) == PER_CLASS for images in samples.values()):
            break
    if any(len(images) != PER_CLASS for images in samples.values()):
        raise RuntimeError("Không tìm đủ 20 ảnh train cho mỗi lớp trong source_dataset.zip")
    return samples


def make_display_image(source_bytes, output_path):
    with Image.open(io.BytesIO(source_bytes)) as source:
        gray = ImageOps.autocontrast(source.convert("L"))
        # Fashion-MNIST uses a black field; invert it for a calm storefront card.
        garment = ImageOps.invert(gray).resize((420, 420), Image.Resampling.LANCZOS)
        garment = ImageEnhance.Contrast(garment).enhance(1.06)
        item = Image.new("RGB", (512, 512), "#f3f0ea")
        # Keep a little breathing room and preserve the original square aspect ratio.
        item.paste(garment.convert("RGB"), (46, 46))
        item.save(output_path, format="PNG", optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=Path("data/source_dataset.zip"))
    parser.add_argument("--output-csv", type=Path, default=Path("sample_data/products.csv"))
    parser.add_argument("--backup-csv", type=Path, default=Path("sample_data/products_30.csv"))
    args = parser.parse_args()
    root = Path.cwd()
    archive_path = (root / args.archive).resolve()
    output_csv = (root / args.output_csv).resolve()
    backup_csv = (root / args.backup_csv).resolve()
    image_dir = output_csv.parent / "images" / "catalog"
    image_dir.mkdir(parents=True, exist_ok=True)

    if output_csv.exists() and not backup_csv.exists():
        backup_csv.write_bytes(output_csv.read_bytes())

    with zipfile.ZipFile(archive_path) as archive:
        prefixes = sorted({name.rsplit("/", 1)[0] + "/" for name in archive.namelist() if name.endswith("/train.csv")})
        if len(prefixes) != 1:
            raise RuntimeError(f"Cần một train.csv trong archive, tìm thấy: {prefixes}")
        prefix = prefixes[0]
        samples = choose_samples(archive, prefix)
        products = []
        for category_id, image_paths in samples.items():
            for number, source_path in enumerate(image_paths, start=1):
                filename = f"train_{category_id}_{number:03}.png"
                output_image = image_dir / filename
                with archive.open(prefix + source_path) as source:
                    make_display_image(source.read(), output_image)
                price = BASE_PRICES[category_id] + (number - 1) * 7000
                stock = 4 + ((category_id * 7 + number * 3) % 22)
                products.append({
                    "name": f"{LABELS[category_id]} mẫu {number:03}",
                    "category_id": category_id,
                    "price": price,
                    "stock": stock,
                    "description": (
                        f"Sản phẩm demo lớp {LABELS[category_id]}. Ảnh được lấy từ tập train "
                        "của bộ dữ liệu phân loại trang phục và phóng mượt trên nền vuông để hiển thị."
                    ),
                    "image": f"images/catalog/{filename}",
                })

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["name", "category_id", "price", "stock", "description", "image"])
        writer.writeheader()
        writer.writerows(products)
    print(f"Created {len(products)} products from {len(samples)} classes x {PER_CLASS} training images.")
    print(f"CSV: {output_csv}")
    print(f"Images: {image_dir}")
    if backup_csv.exists():
        print(f"Previous sample CSV preserved at: {backup_csv}")


if __name__ == "__main__":
    main()
