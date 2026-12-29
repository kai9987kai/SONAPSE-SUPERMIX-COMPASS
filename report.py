"""Build a single offline HTML companion to the measured budget plots."""
import base64
from pathlib import Path
import json

from render import NAMES


def image(folder, stem, alt):
    data = base64.b64encode((folder / f"{stem}.svg").read_bytes()).decode()
    return f'<img alt="{alt}" src="data:image/svg+xml;base64,{data}">'


def build(receipt, plots, path):
    m = receipt["macro"]
    low, high = m["ci_pp"]
    decision = "Advance to registration" if m["advance"] else "Bar not met"
    stage = ("The next step is a separate registration." if m["advance"] else
             "The experiment stopped at Phase 2. No learned selector or sealed test was run.")
    filters, tabs, panels = "", "", ""
    for i, (key, name) in enumerate(NAMES.items()):
        filters += (f'<input type="radio" id="{key}" name="panel" aria-label="{name}" '
                    f'{"checked" if i == 0 else ""}><label for="{key}">{name}</label>')
        tabs += f'#{key}:checked ~ .charts #{key}-chart {{display:block}}\n'
        ds = receipt["datasets"][key]
        points = ds["curves"]["seen"]["30"]
        pair = ds["paired"]
        wins = sum(p["oracle_only"] for p in pair)
        losses = sum(p["blind_only"] for p in pair)
        chart = image(plots, key, f"Accuracy across budgets, rates and generators on {name}")
        panels += f"""<article id="{key}-chart">
        <p><strong>{name}</strong> · At the primary setting, oracle accuracy was
        {points['oracle'][0]:.2f}% and blind accuracy was {points['no_tags'][0]:.2f}%.
        Across ten corruptions of {ds['split']['eval']['rows']:,} evaluation rows, the oracle alone got
        {wins:,} right and the blind head alone got {losses:,} right.</p>
        <div class="scroll">{chart}</div></article>"""
    overview = image(plots, "headroom", "Oracle accuracy minus blind accuracy with paired 95% intervals")
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SUPERMIX-COMPASS · Development results</title>
<style>
*{{box-sizing:border-box}}body{{font:17px/1.55 system-ui,sans-serif;background:#f1f5f6;margin:0;color:#142e43}}
main{{max-width:1120px;margin:auto;padding:34px 22px 60px}}
header{{border-top:6px solid #6bdfc8;background:#142e43;color:white;padding:clamp(20px,4vw,42px)}}
small{{font-weight:600;letter-spacing:.08em;color:#91dfd3}} h1{{font-size:clamp(29px,4.4vw,50px);line-height:1.1;margin:23px 0}}
header p{{color:#d3e4ee;max-width:805px;margin-bottom:0}}
h2{{font-size:25px;margin:32px 0 10px}}p{{max-width:900px}} .scroll{{overflow:auto}}
img{{width:100%;display:block;min-width:790px}}article img{{min-width:980px}}
label{{display:inline-block;border:1px solid #97abb7;background:white;padding:8px 16px;font-weight:600;cursor:pointer;margin:3px 6px 3px 0}}
input{{position:absolute;opacity:0}}input:focus-visible+label{{outline:3px solid #d78a40}}
input:checked+label{{background:#007567;border-color:#007567;color:white}}
article{{display:none}} {tabs}
footer{{margin-top:28px;border-top:1px solid #c8d6df;color:#455c6d;font-size:14px;overflow-wrap:anywhere}}
@media print{{body{{background:white}} input,label{{display:none}} article{{display:block;break-before:page}} img,article img{{min-width:0}}}}
</style><main>
<header><small>SUPERMIX-COMPASS &nbsp; / &nbsp; DEVELOPMENT STUDY</small>
<h1>{decision} &nbsp;·&nbsp; {m['gap_pp']:+.2f} pp</h1>
<p>Knowing which cells were imputed changed mean accuracy by {m['gap_pp']:+.2f} percentage points
(95% interval {low:+.2f} to {high:+.2f}). The threshold was +3.00 points.
{stage}</p></header>
<div class="scroll">{overview}</div>
<h2>How the comparison works</h2>
<p>Weak imputers replaced randomly chosen values in four real tables. The blind classifier saw the
displayed row. The oracle also knew which cells were imputed, including correct guesses. A third
classifier ignored all drafts. All three used the same rows. The advance rule used the mean of
the four datasets at 30% drafts before any checks.</p>
<p>Intervals resample corruption seeds and groups of identical feature rows together across arms.
They describe uncertainty on this development split. They do not cover new data sources or different model families.</p>
<h2>Explore the verification budgets</h2>
<p>Each check restores one original value. A check costs the same even if the value was already
right. All arms get the same checks. The unseen imputer supplied evaluation drafts only.</p>
{filters}<section class="charts">{panels}</section>
<footer><p>Source · UCI Adult, Heart Disease, Online Shoppers and Wine Quality. Artificial drafts on real rows.
Ten seeds per panel. The charts show row accuracy in percent. Differences use unrounded values.</p>
<p>Protocol {receipt['freeze']}<br>Experiment {receipt['run_commit']}</p></footer></main></html>"""
    path.write_bytes(page.encode("utf-8"))


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    build(json.loads((root / "receipts/headroom.json").read_bytes()), root / "plots", root / "REPORT.html")
