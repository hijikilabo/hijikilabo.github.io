"""Copy only the news files actually served by the new public Pages site."""
import concurrent.futures
import hashlib
import os
from pathlib import Path, PurePosixPath
import subprocess
import urllib.parse
import urllib.request

BASE = "https://hijikilabo-dev.github.io/radiology-technologist-news/"
SOURCE = Path(os.environ["RUNNER_TEMP"]) / "radiology-published-source"
DEST = Path("radiology-technologist-news")
TOP_LEVEL = {"index.html", "sw.js", "manifest.webmanifest"}

subprocess.run(
    ["git", "clone", "--depth", "1", "https://github.com/hijikilabo-dev/radiology-technologist-news.git", str(SOURCE)],
    check=True,
)
paths = subprocess.check_output(
    ["git", "-C", str(SOURCE), "ls-tree", "-r", "-z", "--name-only", "HEAD"]
).decode().split("\0")
files = [
    name for name in paths if name and (
        name in TOP_LEVEL
        or ("/" not in name and name.endswith((".png", ".json")))
        or name.startswith(("archive/", "daily_html/"))
    )
]
assert TOP_LEVEL <= set(files)
assert "news.json" in files and "news_meta.json" in files
assert all((SOURCE / name).is_file() and not (SOURCE / name).is_symlink()
           and ".." not in PurePosixPath(name).parts for name in files)

def verify(name):
    data = (SOURCE / name).read_bytes()
    req = urllib.request.Request(BASE + urllib.parse.quote(name), headers={"Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=30) as response:
        if response.status != 200 or response.geturl() != req.full_url:
            raise RuntimeError("Unexpected public URL: " + name)
        published = response.read()
    if hashlib.sha256(data).digest() != hashlib.sha256(published).digest():
        raise RuntimeError("New Pages has not published this revision: " + name)
    return name, data

changed = [name for name in files if not (DEST / name).is_file()
           or (DEST / name).read_bytes() != (SOURCE / name).read_bytes()]
if not changed:
    print("No source content differences; no commit needed.")
else:
    # Check the entire published revision before any writes.
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        verified = list(pool.map(verify, files))
    for name, data in verified:
        destination = DEST / name
        if name in changed:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
    print(f"Verified {len(verified)} published files, updated {len(changed)}.")
