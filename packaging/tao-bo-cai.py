"""Build the checked Windows install folder from a clone of this release."""
import hashlib
import json
from pathlib import Path
import zipfile


def main():
    packaging = Path(__file__).resolve().parent
    root = packaging.parent
    records = json.loads((packaging / "SHA256.json").read_text(encoding="utf-8"))
    originals = {"ghost-editor/README.md": packaging / "README-upstream.md",
                 "ghost-editor/.gitignore": packaging / "gitignore-upstream.txt"}
    entries = {}
    for name, expected in records.items():
        if name in originals:
            src = originals[name]
        elif name.startswith("ghost-editor/"):
            src = root / name.split("/", 1)[1]
        else:
            src = packaging / name
        if not src.resolve().is_relative_to(root):
            raise ValueError(name)
        b = src.read_bytes()
        if hashlib.sha256(b).hexdigest() != expected:
            b = b.replace(b"\r\n", b"\n")
        if hashlib.sha256(b).hexdigest() != expected:
            raise SystemExit(f"Tệp đã thay đổi so với bản phát hành: {name}")
        entries[name] = b
    entries["SHA256.json"] = (packaging / "SHA256.json").read_bytes()
    output = root / "dist/Ghost-Editor-Windows.zip"
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as archive:
        for name, data in entries.items():
            archive.writestr("Ghost-Editor-Windows/" + name, data)
    print(f"Đã đóng gói {len(entries)} tệp vào {output}")


if __name__ == "__main__":
    main()
