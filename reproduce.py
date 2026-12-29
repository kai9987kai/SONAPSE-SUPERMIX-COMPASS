"""One-command CPU replay from a clone or an extracted source tree."""
import argparse
import importlib.metadata
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parent


def pinned():
    try:
        for line in (ROOT / "requirements.txt").read_text().splitlines():
            name, version = line.split("==")
            if importlib.metadata.version(name) != version:
                return False
    except importlib.metadata.PackageNotFoundError:
        return False
    return True


def bootstrap(args):
    target = ROOT / ".cache" / "replay-venv"
    python = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.exists():
        venv.create(target, with_pip=True)
    subprocess.run([python, "-m", "pip", "install", "--only-binary=:all:", "--disable-pip-version-check",
                    "-r", ROOT / "requirements.txt"], check=True)
    options = ["--development-only"] if args.development_only else []
    subprocess.run([python, ROOT / "reproduce.py", "--bootstrapped", *options], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--development-only", action="store_true", help="skip the upstream Phase 0 checks")
    parser.add_argument("--isolated", action="store_true", help="use a local virtual environment even if pins match")
    parser.add_argument("--bootstrapped", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.isolated or not pinned():
        if args.bootstrapped:
            raise RuntimeError("Pinned packages missing in the replay environment")
        return bootstrap(args)

    from experiment import run
    from verify import recount
    from render import draw
    from report import build

    original = recount()
    if not args.development_only:
        subprocess.run([sys.executable, "audit/replay.py"], check=True)
    with tempfile.TemporaryDirectory(prefix="compass-dev-") as tmp:
        folder = Path(tmp)
        replay = run(folder, original["run_commit"])
        recount(folder)
        for file in folder.iterdir():
            if file.read_bytes() != (ROOT / "receipts" / file.name).read_bytes():
                raise ValueError(f"Exact replay differs at {file.name}. Recorded data preserved.")
        draw(replay, folder / "plots")
        for plot in (folder / "plots").glob("*.svg"):
            if plot.read_bytes() != (ROOT / "plots" / plot.name).read_bytes():
                raise ValueError(f"Figure differs at {plot.name}")
        build(replay, folder / "plots", folder / "REPORT.html")
        if (folder / "REPORT.html").read_bytes() != (ROOT / "REPORT.html").read_bytes():
            raise ValueError("Offline report differs from the recorded version")
    subprocess.run([sys.executable, "-m", "unittest", "-v", "test_screen", "test_evidence"], check=True)
    print("PASS: exact receipts, paired decisions, intervals, five figures, report and ledger.")


if __name__ == "__main__":
    main()
