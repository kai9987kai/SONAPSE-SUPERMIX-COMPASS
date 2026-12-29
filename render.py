"""Draw the Phase 2 figures from the development receipt using only Python's stdlib."""
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET


NAMES = {"adult": "Adult", "heart_disease": "Heart Disease",
         "online_shoppers": "Online Shoppers", "wine_quality": "Wine Quality"}
BUDGETS = (0, 1, 2, 4)
RATES = ("10", "30", "50")
IMPUTERS = {"seen": "Seen imputer · Tree", "unseen": "Unseen imputer · Naive Bayes"}
SERIES = {"no_tags": ("No tags", "#3059A3", "8 4"),
          "oracle": ("Oracle", "#007567", ""),
          "masked": ("Masked", "#913F76", "2 5")}
INK, GRAY, RULE, AMBER = "#142E43", "#4A6173", "#D4DFE7", "#9C4B07"


def ticks(low, high):
    """Evenly spaced ticks bracketing the data, with short decimal labels."""
    raw = (high - low) / 5
    scale = 10 ** math.floor(math.log10(raw))
    step = next(f * scale for f in (1, 2, 2.5, 5, 10) if f * scale >= raw)
    return [i * step for i in range(math.floor(low / step), math.ceil(high / step) + 1)]


class Figure:
    def __init__(self, title, subtitle, height):
        self.svg = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", role="img",
                              width="1320", height=str(height), viewBox=f"0 0 1320 {height}")
        ET.SubElement(self.svg, "title").text = title
        ET.SubElement(self.svg, "desc").text = subtitle
        ET.SubElement(self.svg, "style").text = (
            "text{font-family:Arial,Helvetica,sans-serif;font-variant-numeric:tabular-nums}"
        )
        self.rect(0, 0, 1320, height, "#FFFFFF")
        self.label(36, 36, "SUPERMIX-COMPASS   /   PHASE 2   /   DEVELOPMENT ONLY", 15, GRAY, 700)
        self.label(36, 85, title, 37, INK, 700)
        self.label(36, 119, subtitle, 19, GRAY)
        self.line(36, height - 52, 1284, height - 52, RULE)
        self.label(36, height - 21, "Source · receipts/headroom.json", 15, GRAY)
        self.label(1284, height - 21, "Equal-weight seed means", 15, GRAY, anchor="end")

    def label(self, x, y, value, size=16, color=INK, weight=400, anchor="start"):
        ET.SubElement(self.svg, "text", x=str(x), y=str(y), fill=color, **{
            "font-size": str(size), "text-anchor": anchor, "font-weight": str(weight)
        }).text = str(value)

    def rect(self, x, y, w, h, color):
        ET.SubElement(self.svg, "rect", x=str(x), y=str(y), width=str(w), height=str(h), fill=color)

    def line(self, x1, y1, x2, y2, color, width=1, dash=""):
        line = ET.SubElement(self.svg, "line", x1=str(x1), y1=f"{y1:.3f}", x2=str(x2),
                             y2=f"{y2:.3f}", stroke=color, **{"stroke-width": str(width)})
        if dash:
            line.set("stroke-dasharray", dash)

    def marker(self, x, y, key):
        color = SERIES[key][1]
        if key == "masked":
            points = f"{x},{y-6} {x-6},{y+5} {x+6},{y+5}"
            ET.SubElement(self.svg, "polygon", points=points, fill=color)
        elif key == "no_tags":
            self.rect(x - 4, y - 4, 8, 8, color)
        else:
            ET.SubElement(self.svg, "circle", cx=str(x), cy=str(y), r="5", fill=color)

    def save(self, path):
        ET.indent(self.svg)
        path.write_bytes(ET.tostring(self.svg, encoding="utf-8") + b"\n")


def accuracy(name, curves):
    fig = Figure(f"{name} · Accuracy by verification budget",
                 "Budget B counts verified cells per row. Each method checks the same uniformly "
                 "random cells. No learned selection.", 957)
    legend = ("No tags", "Oracle (tag-conditioned)", "Masked (ignore drafts) · sensitivity")
    for x, key, label in zip((36, 287, 692), SERIES, legend):
        _, color, dash = SERIES[key]
        fig.line(x, 154, x + 50, 154, color, 3, dash)
        fig.marker(x + 25, 154, key)
        fig.label(x + 63, 160, label, 18, color, 700)

    values = []
    for source in IMPUTERS:
        for rate in RATES:
            for key in SERIES:
                row = curves[source][rate][key]
                if len(row) != len(BUDGETS) or any(not 0 <= v <= 100 for v in row):
                    raise ValueError(f"Invalid accuracies for {name}, {source}, {rate}, {key}")
                values.extend(row)
    # One shared scale per dataset. The data table preserves close or overlapping traces.
    pad = max(0.5, 0.07 * (max(values) - min(values)))
    axis = [v for v in ticks(min(values) - pad, max(values) + pad) if 0 <= v <= 100]
    for i, (source, imputer) in enumerate(IMPUTERS.items()):
        top = 187 + i * 356
        fig.rect(36, top, 1248, 38, "#EDF3F7")
        fig.label(48, top + 26, imputer, 20, INK, 700)
        fig.label(1272, top + 25, "Mean accuracy (%)", 17, GRAY, anchor="end")

        def ordinate(value):
            return round(top + 213 - 129 * (value - axis[0]) / (axis[-1] - axis[0]), 3)

        for j, rate in enumerate(RATES):
            left = 36 + j * 426
            xs = [left + 106 + 65 * b for b in BUDGETS]
            panel = curves[source][rate]
            title = f"{rate}% drafts" + (" · primary rate" if rate == "30" else "")
            fig.label(left + 198, top + 65, title, 18, INK, 700, "middle")
            for value in axis:
                y = ordinate(value)
                fig.label(left + 72, y + 5, f"{value:g}", 15, GRAY, anchor="end")
                fig.line(left + 83, y, left + 390, y, RULE)
            fig.label(left + 8, top + 243, "B", 16, GRAY, 700)
            for x, budget in zip(xs, BUDGETS):
                fig.label(x, top + 243, budget, 16, GRAY, 700, "middle")
            fig.line(left, top + 253, left + 396, top + 253, RULE)
            for k, (key, (label, color, dash)) in enumerate(SERIES.items()):
                y = top + 277 + 24 * k
                fig.label(left + 8, y, label, 16, color, 700)
                ys = [ordinate(v) for v in panel[key]]
                for x1, x2, y1, y2 in zip(xs, xs[1:], ys, ys[1:]):
                    fig.line(x1, y1, x2, y2, color, 2.6, dash)
                for x, point, v in zip(xs, ys, panel[key]):
                    fig.marker(x, point, key)
                    fig.label(x, y, f"{v:.2f}", 16, color, anchor="middle")
    return fig


def headroom(datasets, macro=None):
    rows = [(name, datasets[key]) for key, name in NAMES.items()]
    if macro is not None:
        rows.append(("Mean across four", macro))
    end_y = 195 + 78 * len(rows)
    fig = Figure("How much do oracle tags improve accuracy?",
                 "Oracle minus No tags in percentage points (pp) · Seen tree imputer · "
                 "30% drafts · No checks (B = 0)", end_y + 108)
    bounds = [-0.5, 3.5]
    for name, row in rows:
        low, high = row["ci_pp"]
        bounds.extend((low, high, row["gap_pp"]))
        if low > high or not all(map(math.isfinite, bounds)):
            raise ValueError(f"Invalid headroom data for {name}")
    axis = ticks(min(bounds), max(bounds))

    def position(value):
        return round(255 + 684 * (value - axis[0]) / (axis[-1] - axis[0]), 3)

    fig.label(36, 179, "Dataset", 17, GRAY, 700)
    fig.label(1056, 179, "Gap (pp)", 17, GRAY, 700, "end")
    fig.label(1284, 179, "95% CI (pp)", 17, GRAY, 700, "end")
    fig.label(position(3), 165, "+3 pp mean threshold", 17, AMBER, 700, "middle")
    for i in (0, 2):
        fig.rect(28, 195 + 78 * i, 1264, 78, "#F3F7FA")
    if macro is not None:
        fig.rect(28, end_y - 78, 1264, 78, "#E1F3F0")
    for tick in axis:
        x = position(tick)
        fig.line(x, 195, x, end_y, RULE)
        fig.label(x, end_y + 27, f"{tick:g}", 16, GRAY, anchor="middle")
    fig.line(position(0), 195, position(0), end_y, GRAY, 2)
    fig.line(position(3), 177, position(3), end_y, AMBER, 2, "6 5")
    for i, (name, row) in enumerate(rows):
        low, high = row["ci_pp"]
        gap = row["gap_pp"]
        y = 234 + i * 78
        fig.label(36, y + 6, name, 20, INK, 700)
        fig.line(position(low), y, position(high), y, INK, 3)
        for end in (low, high):
            fig.line(position(end), y - 8, position(end), y + 8, INK, 2)
        x = position(gap)
        fig.rect(x - 7, y - 7, 14, 14, SERIES["oracle"][1])
        fig.label(1056, y + 6, f"{gap:+.2f}", 20, INK, 700, "end")
        fig.label(1284, y + 6, f"[{low:+.2f}, {high:+.2f}]", 19, INK, anchor="end")
    return fig


def draw(report, out_dir):
    datasets = report["datasets"]
    figures = {key: accuracy(name, datasets[key]["curves"]) for key, name in NAMES.items()}
    figures["headroom"] = headroom(datasets, report.get("macro"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for stem, figure in figures.items():
        figure.save(out_dir / f"{stem}.svg")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    draw(json.loads((root / "receipts" / "headroom.json").read_bytes()), root / "plots")
