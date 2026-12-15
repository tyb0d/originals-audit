"""Generate two miniature archives of simulated bytes for the walkthrough."""
from pathlib import Path
from zipfile import ZipFile


def main():
    root = Path("example")
    if root.exists():
        raise SystemExit("Use a fresh directory. The example folder already exists.")
    source = root / "source"
    destination = root / "destination"
    source.mkdir(parents=True)
    destination.mkdir()
    (destination / "renamed.jpg").write_bytes(b"abc")
    with ZipFile(source / "part-1.zip", "x") as z:
        z.writestr("year/same.jpg", b"abc")
        z.writestr("album/copy.jpg", b"abc")
    with ZipFile(source / "part-2.zip", "x") as z:
        z.writestr("year/same.jpg", b"xyz")
        z.writestr("motion", b"movie")


if __name__ == "__main__":
    main()
