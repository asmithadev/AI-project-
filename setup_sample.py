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


def fetch(key, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    url = f"https://drive.usercontent.google.com/download?id={IDS[key]}&export=download&confirm=t"
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        target = Path(tmp) / "download"
        subprocess.run(["curl", "-fsSL", "--retry", "2", "--max-time", "120",
                        url, "-o", str(target)], check=True)
        signatures = (b"%PDF-",) if key == "chapter" else (b"\x89PNG", b"\xff\xd8")
        if not target.read_bytes().startswith(signatures):
            raise ValueError(f"Unexpected file for {key}. Check the shared folder.")
        target.replace(path)
        print("Saved", path)


if __name__ == "__main__":
    fetch("chapter", Path("data/Sound.pdf"))
    for item in json.loads(Path("images.json").read_text()):
        fetch(item["id"], Path("data/images") / item["filename"])
