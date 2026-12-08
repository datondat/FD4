from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "data" / "source_dataset.zip"
DEST = ROOT / "data" / "raw"

if (DEST / "train.csv").exists() and (DEST / "images" / "train").is_dir():
    print("Dữ liệu đã được giải nén sẵn trong data/raw.")
else:
    DEST.mkdir(parents=True, exist_ok=True)
    with ZipFile(ARCHIVE) as archive:
        files = [n for n in archive.namelist() if not n.endswith("/")]
        top = files[0].split("/", 1)[0] + "/"
        root = DEST.resolve()
        count = 0
        for name in files:
            if not name.startswith(top):
                continue
            rel = PurePosixPath(name[len(top):])
            target = (DEST / Path(*rel.parts)).resolve()
            if not target.is_relative_to(root):
                raise ValueError(f"Đường dẫn không hợp lệ trong ZIP: {name}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
            count += 1
    print(f"Đã giải nén {count} file dữ liệu vào data/raw.")
