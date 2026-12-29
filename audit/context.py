"""Audit the Supermix starting claims from small pinned files. No remote code runs."""
import hashlib
import json
import math
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "sources" / "context"
REVISIONS = {
    "Supermix": "09fbca973d83a404550fbb85d61ab7b5ad4fc061",
    "supermix-expanse": "1227254ec554296e8247b2a51a0faaf48da43aa2",
    "supermix-v91": "9ea711e3964882fb4ad11691f41c3e928c0d4e18",
}
GITHUB = "https://raw.githubusercontent.com/kai9987kai/Supermix/" + REVISIONS["Supermix"]
RUN = GITHUB + "/output/v91_malecns/"
HF = "https://huggingface.co/Kai9987kai/"
EXPANSE = HF + "supermix-expanse/resolve/" + REVISIONS["supermix-expanse"] + "/"
V91 = HF + "supermix-v91/resolve/" + REVISIONS["supermix-v91"] + "/"
V64_DOC = "V64_LOSS_VERSUS_QUALITY.md"
V91_DOC = "V91_MALECNS_CONNECTOME.md"
FILES = {
    V64_DOC: (GITHUB + "/docs/" + V64_DOC, "6247aff733877a6208eb857971502834357e3ff1a1c676bcbc1d4a0453fdade6"),
    V91_DOC: (GITHUB + "/docs/" + V91_DOC, "ab8a0229e5c5ccfe71cfb91946454609bda1303a1f1ce7e962b2588982bcb913"),
    "A_replies.jsonl": (RUN + "A_replies.jsonl", "8013c32896b87cb211c814e21c431598854ef045f477d56204081e58af8e09f1"),
    "B_replies.jsonl": (RUN + "B_replies.jsonl", "af430ae40f622594a4770e74d6005e627d56c92f4a47120f8a543ce6a03f4709"),
    "A_replies.run.json": (RUN + "A_replies.run.json", "60cb27cc3f81e46cfb514c733c121c3e004dfed252fe501f30b621c9eec1ac36"),
    "cmp_A_vs_B.json": (RUN + "cmp_A_vs_B.json", "3ceb5ec28c84f656547dfba9f9de6c8b2bdde8177e022d0be9ff2581bd373c12"),
    "v91-README.md": (V91 + "README.md", "ddfa6fd0a91b894b602c3098b5e61ca5dfae269ee3d0ac808cf93b29f108a1fd"),
    "eval_report.json": (EXPANSE + "eval_report.json", "a03cd47e3f53d10ba275f4cf9cc6119b9d4725613fdbb13c630054efe9527eb6"),
    "eval_expanse.py": (EXPANSE + "code/expanse/eval_expanse.py", "f2d1499ad45aa5737684eb9a6e85ea7f5624c26b80596e5c7278adc69482af90"),
    "README.md": (EXPANSE + "README.md", "3d18c8c0aade13b7e305b010ae1e5e2416c26dc37988c2dc9f289edf39b640f4"),
}


def fetch(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read(1_000_000)
        except (urllib.error.URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def load(name):
    path = CACHE / name
    url, checksum = FILES[name]
    data = path.read_bytes() if path.exists() else fetch(url)
    if hashlib.sha256(data).hexdigest() != checksum:
        raise ValueError(f"Unexpected SHA-256 for {name}")
    if not path.exists():
        path.write_bytes(data)
    return data


def compare(pairs):
    n = len(pairs)
    a = sum(x for x, _ in pairs)
    b = sum(y for _, y in pairs)
    only_a = sum(x and not y for x, y in pairs)
    only_b = sum(y and not x for x, y in pairs)
    discordant = only_a + only_b
    tail = sum(math.comb(discordant, i) for i in range(min(only_a, only_b) + 1))
    return {
        "n": n,
        "candidate_correct": a,
        "baseline_correct": b,
        "candidate_only_correct": only_a,
        "baseline_only_correct": only_b,
        "accuracy_delta": (a - b) / n,
        "mcnemar_exact_two_sided_p": min(1.0, 2 * tail / 2**discordant),
    }


def v91(files):
    settings = json.loads(files["A_replies.run.json"])["settings"]
    protocol = files[V91_DOC].decode()
    training_seed = int(re.search(r"tokenizer, split, seed (\d+)", protocol)[1])
    published = json.loads(files["cmp_A_vs_B.json"])
    crlf = {}
    transcripts = []
    for arm, role in (("A", "candidate"), ("B", "baseline")):
        data = files[f"{arm}_replies.jsonl"]
        crlf[arm] = hashlib.sha256(data.replace(b"\n", b"\r\n")).hexdigest()
        if crlf[arm] != published[role]["sha256"]:
            raise ValueError("Published transcript checksum mismatch")
        scores = []
        for row in map(json.loads, data.splitlines()):
            key = (row["source"], row["task"], row["prompt"])
            correct = abs(row["predicted"] - row["expected"]) <= settings["tolerance"]
            if row["truncated"] or correct != row["correct"]:
                raise ValueError("Unexpected truncation or scoring disagreement")
            scores.append((key, row["expected"], correct))
        transcripts.append(scores)
    unique = {}
    draws = []
    for (key, target, a), (key_b, target_b, b) in zip(*transcripts, strict=True):
        if key != key_b or target != target_b:
            raise ValueError("Unmatched transcripts")
        if unique.setdefault(key, (target, a, b)) != (target, a, b):
            raise ValueError("Inconsistent duplicate")
        draws.append((a, b))
    paired = compare([(x, y) for _, x, y in unique.values()])
    if paired != published["overall"] or len(draws) != settings["novel_requested"]:
        raise ValueError("Transcript results disagree with the paired audit")
    return {
        "evidence": "Rescored parsed numbers in matched reply logs. A is real, B is rewired.",
        "training_seed": training_seed,
        "evaluation": settings,
        "all_draws": compare(draws),
        "unique_inputs": paired,
        "duplicate_draws": len(draws) - len(unique),
        "sha256_after_lf_to_crlf": crlf,
    }


def expanse(files):
    report = json.loads(files["eval_report.json"])
    null = report["ablations"]["cns_rewired"]
    losses = {}
    for source, actual in report["dev_loss"].items():
        rewired = null["dev_loss"][source]
        if (actual["rows"] != rewired["rows"]
                or actual["rows_covered_by_all"] != rewired["rows_covered_by_all"]
                or actual["expanse"]["coverage"] != rewired["expanse"]["coverage"]):
            raise ValueError(f"Coverage changed for {source}")
        record = {
            "rows": actual["rows"],
            "common_rows": actual["rows_covered_by_all"],
            "covered_rows": round(actual["expanse"]["coverage"] * actual["rows"]),
        }
        for field in ("loss_common", "loss_covered"):
            real = actual["expanse"][field]
            swap = rewired["expanse"][field]
            record[field] = {"real": real, "rewired": swap,
                             "rewired_minus_real": None if real is None else swap - real}
        losses[source] = record
    return {
        "evidence": "Differences of reported token-weighted dev losses after inference rewiring.",
        "seed": report["seed"],
        "null": null["info"],
        "config": {k: report["args"][k] for k in ("ablations", "ablation_gen", "seq", "batch")},
        "nats_per_reply_token": losses,
    }


def v64(files):
    table = {}
    measurement = files[V64_DOC].decode().split("## The measurement", 1)[1].split("##", 1)[0]
    for line in measurement.splitlines():
        if line.startswith("|"):
            row = [s.strip() for s in line.replace("**", "").strip("|").split("|")]
            if len(row) == 3:
                table[row[0]] = row[1:]
    rates = list(map(float, table["mean verbatim rate"]))
    return {
        "evidence": "Ratio of rounded published means. Prompt-level data and seed unavailable in note.",
        "seed": None,
        "checkpoints": table[""],
        "dev_loss": list(map(float, table["dev loss"])),
        "judged_novel": table["replies judged novel"],
        "too_short": table["replies too short to judge (degenerate)"],
        "mean_verbatim_rate": rates,
        "fold_change": rates[1] / rates[0],
    }


def main():
    CACHE.mkdir(exist_ok=True, parents=True)
    files = {name: load(name) for name in FILES}
    receipt = {
        "commits": REVISIONS,
        "sources": {name: {"url": url, "sha256": digest} for name, (url, digest) in FILES.items()},
        "v91": v91(files),
        "expanse": expanse(files),
        "v64": v64(files),
    }
    dest = ROOT / "receipts" / "context.json"
    dest.parent.mkdir(exist_ok=True)
    dest.write_bytes((json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode())
    print("Supermix context checks complete", dest.name)


if __name__ == "__main__":
    main()
