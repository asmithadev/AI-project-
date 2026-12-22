"""Fetch assignment materials on demand. No chapter is sent to a model here."""
import json
from pathlib import Path
import subprocess
import tempfile

IDS = {
    "bell": "1JROXUI6GCZSAIdfEAoYwPKjG4fhaz-bY",
    "voice": "1V0lVvK4smNRgVX0bSIQ8DNuxipNRSVS0",
    "wave": "1T5CpcGE2PrtmiLybIjbe2Ygn2CoK7o0b",
    "reflection": "1f_wNdsoNUWJlbrh8iB8NLeJEbunUK8zc",
    "band": "1H-Iyop1HYjaDqOHJ1JkFR3w_7vej91OZ",
    "music": "1pxrs990WRi0iKL8BVkFbg-1YZc00ZC2r",
    "chapter": "1rr0QXUjXUNDTmeazfgKL-bDgIT9tuoLs",
}


def complete(key, path):
    """Check both ends so partial downloads cannot pass on magic bytes alone."""
    data = path.read_bytes()
    if key == "chapter":
        return data.startswith(b"%PDF-") and b"%%EOF" in data[-1024:]
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return data.endswith(b"IEND\xaeB\x60\x82")
    return data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9")


def fetch(key, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if not complete(key, path):
            raise ValueError(f"Move the incomplete file {path} aside, then rerun setup.")
        return
    url = f"https://drive.usercontent.google.com/download?id={IDS[key]}&export=download&confirm=t"
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        target = Path(tmp) / "download"
        subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "120",
                        url, "-o", str(target)], check=True)
        if not complete(key, target):
            raise ValueError(f"Unexpected file for {key}. Check the shared folder.")
        target.replace(path)
        print("Saved", path)


if __name__ == "__main__":
    fetch("chapter", Path("data/Sound.pdf"))
    for item in json.loads(Path("images.json").read_text()):
        fetch(item["id"], Path("data/images") / item["filename"])
