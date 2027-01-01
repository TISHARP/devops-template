"""Build the standard-library sample into a deterministic Python zipapp."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "example"
DIST = ROOT / "dist"


def main() -> None:
    """Package only the source files needed to execute the sample application."""
    DIST.mkdir(exist_ok=True)
    with ZipFile(DIST / "app.pyz", "w") as archive:
        for name in ("__main__.py", "core.py"):
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, (SOURCE / name).read_bytes())
    print("Built dist/app.pyz")


if __name__ == "__main__":
    main()
