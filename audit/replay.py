"""Rebuild the five Phase 0 receipts without changing the recorded originals."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources"
COMMITS = {
    "OUTBOUND": "9ca9427e2799584725f055c08c8dfe703bed9f8c",
    "COUNTERPOINT": "5bcd742c8f2aef5173b2564b1329c70cfb350933",
    "AION": "597c9daec944cf2bd0b48355bc81cc34de7a48e0",
    "TRANSFER": "92dc0384c98627bc4270691b444c4caee59bd450",
}
SPARSE = {
    "COUNTERPOINT": [
        "/*.md", "/configs/", "/runs/v2/*/16/*.cpt", "/runs/v2/reference.cpt",
        "/runs/v2/locked.json.gz", "/runs/v2/receipt.json", "/runs/v3/*/models.bin",
        "/runs/v3/reference.cpt", "/runs/v3/locked.json.gz", "/runs/v3/receipt.json",
        "/frontier/", "/challenge/", "/counterpoint/",
    ],
    "AION": ["/SHA256SUMS", "/baselines/", "/configs/", "/evidence/",
             "/experiments/", "/reports/", "/research/", "/src/"],
}
ENV = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")


def git(directory, *args, data=None):
    return subprocess.check_output(
        ["git", "-C", str(directory), *args], input=data, env=ENV,
    )


def checkout(name, directory, local=None):
    """Build a pinned checkout, borrowing only Git objects from a matching cache."""
    revision = COMMITS[name]
    git(directory.parent, "init", "-q", str(directory))
    git(directory, "config", "core.autocrlf", "false")
    git(directory, "remote", "add", "origin",
        f"https://github.com/kai9987kai/SONAPSE-SUPERMIX-{name}.git")
    if local is not None:
        # A normal local clone of a shallow partial repository can request its
        # entire missing history. Use an alternate object store and a shallow
        # boundary in the private repo, leaving the original checkout alone.
        objects = git(local, "rev-parse", "--path-format=absolute", "--git-path", "objects")
        (directory / ".git/objects/info/alternates").write_bytes(objects)
        (directory / ".git/shallow").write_bytes((revision + "\n").encode())
        if name in SPARSE:
            git(directory, "config", "remote.origin.promisor", "true")
            git(directory, "config", "remote.origin.partialclonefilter", "blob:none")
    else:
        options = ["--filter=blob:none"] if name in SPARSE else []
        git(directory, "fetch", "-q", "--no-tags", "--depth=1", *options, "origin", revision)
    if name in SPARSE:
        patterns = "\n".join(SPARSE[name]) + "\n"
        git(directory, "sparse-checkout", "set", "--no-cone", "--stdin", data=patterns.encode())
    git(directory, "checkout", "-q", "--detach", revision)
    if git(directory, "rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError(f"{name} did not resolve to {revision}")


def prepare(name, target):
    cached = SOURCES / name
    if not cached.exists():
        print(f"Fetching {name} at {COMMITS[name]}", flush=True)
        checkout(name, cached)
    try:
        head = git(cached, "rev-parse", "--verify", "--quiet", "HEAD") if (cached / ".git").exists() else b""
    except subprocess.CalledProcessError:
        head = b""
    if head.decode().strip() == COMMITS[name]:
        checkout(name, target, local=cached)
    else:
        print(f"Preserving existing {name} cache and fetching a private copy", flush=True)
        checkout(name, target)


def reference(name):
    path = f"receipts/{name}.json"
    if (ROOT / ".git").exists():
        return git(ROOT, "show", f"HEAD:{path}")
    return (ROOT / path).read_bytes()  # Source archive without Git metadata.


def run(work, name):
    expected = reference(name)
    script = work / "audit" / f"{name}.py"
    shutil.copyfile(ROOT / "audit" / script.name, script)
    subprocess.run([sys.executable, "-I", "-B", str(script)], check=True, cwd=work, env=ENV)
    result = (work / "receipts" / f"{name}.json").read_bytes()
    if result != expected:
        raise ValueError(f"{name}.json differs from its reference. "
                         f"Expected SHA-256 {hashlib.sha256(expected).hexdigest()}, "
                         f"got {hashlib.sha256(result).hexdigest()}")
    print(f"Verified {name}.json {hashlib.sha256(result).hexdigest()}", flush=True)


def main():
    SOURCES.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="compass-audit-") as folder:
        work = Path(folder).resolve()
        for directory in ("sources", "receipts", "audit"):
            (work / directory).mkdir()
        for name in COMMITS:
            prepare(name, work / "sources" / name)
            run(work, name.lower())
        # The context script verifies every digest before writing its receipt.
        cache = SOURCES / "context"
        stage = work / "sources" / "context"
        stage.mkdir()
        if cache.is_dir():
            for path in cache.iterdir():
                if path.is_file() and path.suffix in {".md", ".json", ".jsonl", ".py"}:
                    shutil.copyfile(path, stage / path.name)
        run(work, "context")
        cache.mkdir(exist_ok=True)
        for path in stage.iterdir():
            if not (cache / path.name).exists():
                shutil.copyfile(path, cache / path.name)
    print("All five Phase 0 receipts matched byte for byte.")


if __name__ == "__main__":
    main()
