"""Load the four COMPASS development tables without fitting or splitting."""
import csv
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from decimal import Decimal
from http.client import HTTPException
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache" / "uci"
NAMES = ("adult", "heart_disease", "online_shoppers", "wine_quality")
SOURCES = json.loads((ROOT / "data_sources.json").read_bytes())["datasets"]


def _fetch(filename, spec):
    """Atomically cache a verified copy and validate it on every read."""
    CACHE.mkdir(exist_ok=True, parents=True)
    dest = CACHE / filename

    def valid(data):
        return (len(data) == spec["bytes"]
                and hashlib.sha256(data).hexdigest() == spec["sha256"])

    if dest.is_file() and valid(data := dest.read_bytes()):
        return data
    for attempt in range(3):
        try:
            with urllib.request.urlopen(spec["url"], timeout=45) as source:
                data = source.read(spec["bytes"] + 1)
            if not valid(data):
                raise ValueError(f"Wrong size or SHA-256 for {filename}")
            break
        except (OSError, HTTPException, ValueError) as exc:
            if attempt == 2:
                raise RuntimeError(f"Unable to verify {filename} from {spec['url']}") from exc
            time.sleep(2 ** attempt)
    with NamedTemporaryFile(dir=CACHE, delete=False) as tmp:
        tmp_path = Path(tmp.name)
        tmp.write(data)
    try:
        tmp_path.replace(dest)
    finally:
        tmp_path.unlink(missing_ok=True)
    return data


def _parts(spec):
    if "files" in spec:
        for name, entry in spec["files"].items():
            yield name, entry, _fetch(name, entry)
    else:
        archive = spec["archive"]
        raw = _fetch(archive["filename"], archive)
        with zipfile.ZipFile(io.BytesIO(raw)) as bundle:
            for name, entry in spec["members"].items():
                data = bundle.read(name)
                if hashlib.sha256(data).hexdigest() != entry["sha256"]:
                    raise ValueError(f"Wrong SHA-256 for {name}")
                yield name, entry, data


def _canonical(value):
    """Use one exact decimal spelling, including for numeric category IDs."""
    if value == "?" or value.isdigit():
        return value
    number = Decimal(value)
    if not number.is_finite():
        raise ValueError(f"Nonfinite value {value!r}")
    return format(number.normalize(), "f") if number else "0"


def _parse(name, data, entry, features):
    text = io.StringIO(data.decode("utf-8"))
    for _ in range(entry.get("header_lines", 0)):
        next(text)
    reader = csv.reader(text, delimiter=";" if name == "wine_quality" else ",")
    if name in ("online_shoppers", "wine_quality"):
        header = next(reader)
        indices = [header.index(col) for col in features]
        label = header.index("Revenue" if name == "online_shoppers" else "quality")
    for record in reader:
        if not record:
            continue
        row = [cell.strip() for cell in record]
        if name == "adult":
            if len(row) != 15:
                raise ValueError("Unexpected Adult column count")
            yield row[:2] + row[4:14], {"<=50K": 0, ">50K": 1}[row[-1].rstrip(".")]
        elif name == "heart_disease":
            if len(row) != 14:
                raise ValueError("Unexpected Heart Disease column count")
            cells = ["?" if cell in ("-9", "-9.0") else _canonical(cell) for cell in row[:13]]
            yield cells, int(float(row[-1]) > 0)
        elif name == "online_shoppers":
            yield [row[j] for j in indices], {"TRUE": 1, "FALSE": 0}[row[label]]
        else:
            yield [row[j] for j in indices], int(float(row[label]) >= 6)


def load(name):
    """Return raw X, binary y, ordered feature names and numeric column indices."""
    if name not in NAMES:
        raise ValueError(f"Unknown development dataset {name!r}")
    spec = SOURCES[name]
    features, numeric = list(spec["features"]), list(spec["numeric"])
    rows, labels = [], []
    digest = hashlib.sha256()
    for filename, entry, data in _parts(spec):
        start = len(rows)
        for row, target in _parse(name, data, entry, features):
            for j in numeric:
                row[j] = _canonical(row[j])
            rows.append(row)
            labels.append(target)
            digest.update(("\t".join(row + [str(target)]) + "\n").encode("utf-8"))
        if len(rows) - start != entry["rows"]:
            raise ValueError(f"Unexpected row count for {filename}")
    X = np.asarray(rows, dtype=str)
    y = np.asarray(labels, dtype=np.int8)
    if (X.shape != (spec["rows"], len(features)) or int(y.sum()) != spec["positive"]
            or int((X == "?").sum()) != spec["missing_cells"]
            or digest.hexdigest() != spec["table_sha256"]):
        raise ValueError(f"Parsed data differ from the recorded {name} table")
    return X, y, features, numeric


if __name__ == "__main__":
    for dataset in NAMES:
        values, targets, _, _ = load(dataset)
        print(dataset, values.shape, int(targets.sum()), SOURCES[dataset]["table_sha256"])
