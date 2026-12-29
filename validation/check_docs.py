"""Check the COMPASS tables, verification files and freeze history from the repository root."""
import csv, json, re, statistics, subprocess, zipfile
from pathlib import Path
from urllib.parse import urlsplit, unquote
from hashlib import sha256
from xml.etree import ElementTree
import base64

if not __debug__:
    raise RuntimeError("Run without -O to enable verification")

folder = Path("validation")
manifest = json.loads((folder / "validation.json").read_bytes())
for name, expected in manifest["protocol_and_result_sha256"].items():
    assert sha256(Path(name).read_bytes()).hexdigest() == expected, name
for name, expected in manifest["screenshots"].items():
    assert sha256((folder / name).read_bytes()).hexdigest() == expected, name
for item in manifest["local_verification"]:
    log = (folder / item["log"]).read_bytes()
    assert sha256(log).hexdigest() == item["sha256"], item["log"]
    assert f"Ran {item['tests_passed']} tests".encode() in log and b"\nOK\n" in log

archive = folder / manifest["zip"]["name"]
revision = manifest["checkout"]
assert sha256(archive.read_bytes()).hexdigest() == manifest["zip"]["sha256"]
with zipfile.ZipFile(archive) as bundle:
    assert bundle.comment.decode() == revision
    prefix = "SUPERMIX-COMPASS/"
    names = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", revision], text=True).splitlines()
    assert len(names) == manifest["zip"]["files"]
    assert sorted(n for n in bundle.namelist() if not n.endswith("/")) == sorted(prefix + n for n in names)
    for name in names:
        assert bundle.read(prefix + name) == subprocess.check_output(["git", "show", f"{revision}:{name}"]), name
print("Archive contents, logs, screenshots and result hashes verified")

files = subprocess.check_output(['git','ls-files'],text=True).splitlines()
count = 0
for f in files:
    p=Path(f)
    if p.suffix=='.md':
        s=p.read_text(encoding='utf-8')
        for href in re.findall(r'\]\(([^)]+)\)',s):
            url=urlsplit(href)
            if not url.scheme and url.path:
                link=p.parent/unquote(url.path)
                assert link.exists(),(f,link)
                count+=1
    if p.suffix in ['.json','.svg']:
        if p.suffix=='.json':
            json.loads(p.read_bytes())
        else:
            assert ElementTree.parse(p).getroot().tag.endswith('}svg')
print(count,'working local documentation links')
charts=[base64.b64decode(x) for x in re.findall('data:image/svg\\+xml;base64,([^"]+)',Path('REPORT.html').read_text(encoding='utf-8'))]
assert len(charts)==5 and set(charts)=={p.read_bytes() for p in Path('plots').glob('*.svg')}
print('offline report embeds exactly all 5 measured plots')
r=json.load(open('receipts/headroom.json'))
for f,h in r['sha256'].items():
    data=subprocess.check_output(['git','show',r['run_commit']+':'+f])
    assert sha256(data).hexdigest()==h and data==Path(f).read_bytes()
assert subprocess.check_output(['git','show',r['freeze']+':PREREG.md'])==Path('PREREG.md').read_bytes()
subprocess.run(['git','merge-base','--is-ancestor',r['freeze'],r['run_commit']],check=True)
subprocess.run(['git','merge-base','--is-ancestor',r['run_commit'],'a572e1d'],check=True)
print('protocol before implementation before results, original bytes retained')
records=list(csv.DictReader(open('receipts/paired_counts.csv')))
doc=Path('VERDICT.md').read_text(encoding='utf-8').replace('−','-')
readme=Path('README.md').read_text(encoding='utf-8').replace('−','-')
def fmt(x):
    return f'{x:+.3f}'
def pct(x):
    return f'{x:.3f}%'
for name,ds in r['datasets'].items():
    subset=[t for t in records if t['dataset']==name and t['generator']=='seen' and t['rate_pct']=='30' and t['budget']=='0']
    assert len(subset)==10
    totals={key:sum(int(t[key]) for t in subset) for key in ('oracle_only_vs_blind','blind_only_vs_oracle','n','oracle_correct','blind_correct')}
    n=totals['n']
    a,b=pct(100*totals['blind_correct']/n),pct(100*totals['oracle_correct']/n)
    w,l=totals['oracle_only_vs_blind'],totals['blind_only_vs_oracle']
    gap=fmt(100*(w-l)/n)
    ci='['+', '.join(fmt(a) for a in ds['ci_pp'])+']'
    assert f"| {n//10:,} | {a} | {b} | {w:,} | {l:,} | {gap} | {ci} |" in doc, (name,ci)
    assert f"| {n//10:,} | {gap} pp |" in readme
    cells=[k['30']['seen'] for k in ds['corruption'].values()]
    counts={k:sum(t[k] for t in cells) for k in cells[0]}
    values=[counts['drafts']/counts['eligible'],counts['raw_changed']/counts['drafts'],counts['codes_changed']/counts['drafts']]
    assert ' | '.join(f'{100*x:.2f}%' for x in values) in doc
for mode in ('seen','unseen'):
    curves=[d['curves'][mode]['30'] for d in r['datasets'].values()]
    m=[statistics.mean(x[arm][b] for x in curves) for arm,b in [('no_tags',0),('oracle',0),('masked',0),('no_tags',2),('no_tags',3),('oracle',3)]]
    assert ' | '.join(map(pct,m)) in doc,m
print('primary table, paired counts, corruption rates, diagnostic means and README differences match inputs')
