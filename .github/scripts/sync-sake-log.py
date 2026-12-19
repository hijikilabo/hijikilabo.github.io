"""Keep the original KanLog URL aligned with the published GitHub Pages files."""
import concurrent.futures
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import urllib.parse
import urllib.request

BASE = "https://hijikilabo-dev.github.io/sake-log/"
SOURCE = Path(os.environ["RUNNER_TEMP"]) / "sake-log-published-source"
DEST = Path("sake-log")

subprocess.run(
    ["git", "clone", "--depth", "1", "--branch", "gh-pages",
     "https://github.com/hijikilabo-dev/sake-log.git", str(SOURCE)],
    check=True,
)
paths = subprocess.check_output(
    ["git", "-C", str(SOURCE), "ls-tree", "-r", "-z", "--name-only", "HEAD"]
).decode().split("\0")
files = [name for name in paths if name == "index.html" or name.startswith("beer-save/")]
required = {"index.html", "beer-save/index.html", "beer-save/log.html",
            "beer-save/manifest.webmanifest", "beer-save/sw.js",
            "beer-save/beer-catalog.json", "beer-save/beer-store.js"}
assert required <= set(files)
assert all((SOURCE / name).is_file() and not (SOURCE / name).is_symlink()
           and ".." not in PurePosixPath(name).parts for name in files)

def verify(name):
    data = (SOURCE / name).read_bytes()
    request = urllib.request.Request(
        BASE + urllib.parse.quote(name), headers={"Cache-Control": "no-cache"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 200 or response.geturl() != request.full_url:
            raise RuntimeError("Unexpected public URL: " + name)
        published = response.read()
    if data != published:
        raise RuntimeError("New Pages has not published this revision: " + name)
    return name, data

catalog = json.loads((SOURCE / "beer-save/beer-catalog.json").read_bytes())
assert isinstance(catalog["version"], str)
assert catalog["products"] and all(
    isinstance(product["janCode"], str) and isinstance(product["productName"], str)
    for product in catalog["products"]
)
changed = [name for name in files if not (DEST / name).is_file()
           or (DEST / name).read_bytes() != (SOURCE / name).read_bytes()]
if changed or os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        verified = list(pool.map(verify, files))
    for name, data in verified:
        if name in changed:
            destination = DEST / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
    print(f"Verified {len(verified)} published files, updated {len(changed)}.")
else:
    print("No source content differences; no commit needed.")
