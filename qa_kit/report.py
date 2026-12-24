"""One report for every suite: a page anyone can read, and a short summary for the pipeline."""

import html
from collections import Counter
from datetime import datetime

from . import config, results

CSS = """
:root{--ink:#1d2a33;--quiet:#55646f;--line:#d9dfe3;--ground:#f4f6f7;--pass:#0b6e4f;--fail:#a3262a;--other:#8a5a00}
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font:15px/1.55 system-ui,'Segoe UI',sans-serif}
main{max-width:1080px;margin:0 auto;padding:28px 20px}
h1{font-size:1.6rem;margin:0 0 4px}
.quiet{color:var(--quiet);margin:0}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;margin:20px 0}
.cards div,.tools,details,table{background:#fff;border:1px solid var(--line);border-radius:8px}
.cards div{padding:12px 16px}
.cards b{display:block;font-size:1.7rem;line-height:1.2}
.pass b,.v-PASS{color:var(--pass)}
.fail b,.v-FAIL{color:var(--fail)}
.v-BLOCKED,.v-SKIPPED{color:var(--other)}
table{border-collapse:separate;border-spacing:0;width:100%;margin:0 0 20px}
th,td{text-align:start;padding:8px 14px;border-top:1px solid var(--line);vertical-align:top}
thead th{border-top:0;font-size:.85rem;color:var(--quiet)}
.tools{display:flex;gap:12px;flex-wrap:wrap;padding:12px 16px;position:sticky;top:0;z-index:1}
.tools label{font-size:.85rem;color:var(--quiet)}
.tools input,.tools select{display:block;font:inherit;padding:6px 8px;border:1px solid #83919b;border-radius:6px}
.tools input{width:260px;max-width:100%}
#shown{align-self:end;margin-inline-start:auto}
details{margin-top:8px}
summary{display:grid;grid-template-columns:76px 74px 1fr auto;gap:12px;padding:10px 16px;cursor:pointer}
summary b{letter-spacing:.02em}
.body{padding:4px 16px 16px;border-top:1px solid var(--line)}
.body table{margin:8px 0 14px}
.body h3{font-size:.9rem;margin:14px 0 4px}
.problem{color:var(--fail);font-weight:600}
code,ol{font:13px/1.6 ui-monospace,Menlo,monospace}
ol{margin:0;padding-inline-start:28px}
img{max-width:100%;max-height:560px;border:1px solid var(--line);border-radius:6px}
td,li,code,a,.problem{overflow-wrap:anywhere}
@media(max-width:640px){
th,td{padding:8px 6px}
summary{grid-template-columns:70px 1fr}
summary span:nth-of-type(n+2){grid-column:1/-1}
}
"""

JS = """
const get=(id)=>document.getElementById(id);
function filter(){
  const words=get('search').value.toLowerCase(),verdict=get('verdict').value,area=get('area').value;
  let shown=0;
  for(const row of document.querySelectorAll('details')){
    const fits=(!verdict||row.dataset.verdict===verdict)&&(!area||row.dataset.area===area)
      &&row.textContent.toLowerCase().includes(words);
    row.hidden=!fits;
    shown+=fits;
  }
  get('shown').textContent='Showing '+shown+' of '+document.querySelectorAll('details').length;
}
for(const id of ['search','verdict','area'])get(id).addEventListener('input',filter);
filter();
"""


def page(known, lock, build=config.BUILD):
    """The full report as one HTML file that opens without a server."""
    suites = results.load(build)
    if not suites:
        raise SystemExit("There are no results to report. Run the tests first.")
    rows = [row | {"suite": suite["suite"]} for suite in suites for row in suite["rows"]]
    order = {"FAIL": 0, "BLOCKED": 1, "SKIPPED": 2, "PASS": 3}
    rows.sort(key=lambda row: (order[row["verdict"]], row["rules"][0]["id"]))
    counts = Counter(row["verdict"] for row in rows)
    areas = list(dict.fromkeys(rule.area for rule in known.values()))
    e = html.escape
    versions = ", ".join(sorted({suite["version"] for suite in suites}))
    finished = datetime.fromisoformat(max(suite["finished"] for suite in suites))
    parts = [
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        f"<title>Test report</title><style>{CSS}</style></head><body><main>",
        f"<h1>{_headline(counts)}</h1>",
        f"<p class='quiet'>Version {e(versions)}, finished {finished:%d %b %Y, %H:%M} UTC. "
        f"Plan reviewed by {e(lock['reviewer'] if lock else 'nobody')}.</p>",
        "<div class='cards'>",
        f"<div><b>{len(rows)}</b>tests</div>",
        f"<div class='pass'><b>{counts['PASS']}</b>passed</div>",
        f"<div class='{'fail' if counts['FAIL'] else ''}'><b>{counts['FAIL']}</b>failed</div>",
        f"<div><b>{counts['BLOCKED'] + counts['SKIPPED']}</b>did not run</div>",
        f"<div><b>{_coverage(rows, known):.0f}%</b>of the rules tested</div></div>",
        _areas(rows, known, areas),
        "<div class='tools'><label>Search<input id='search' type='search'></label>",
        "<label>Result<select id='verdict'><option value=''>All</option>",
        *[f"<option>{verdict}</option>" for verdict in order],
        "</select></label><label>Area<select id='area'><option value=''>All</option>",
        *[f"<option>{e(area)}</option>" for area in areas],
        "</select></label><span id='shown' class='quiet' role='status'></span></div>",
        *[_case(row, known) for row in rows],
        f"</main><script>{JS}</script></body></html>",
    ]
    return "\n".join(parts)


def _coverage(rows, known):
    """The share of rules this run really tested, whatever the plan promised."""
    ran = {link["id"] for row in rows if row["verdict"] in ("PASS", "FAIL") for link in row["rules"]}
    return 100 * len(ran & set(known)) / len(known)


def _headline(counts):
    if counts["FAIL"]:
        return f"{counts['FAIL']} of {sum(counts.values())} tests failed"
    if counts["BLOCKED"] + counts["SKIPPED"]:
        return "No failure, but some tests did not run"
    return f"All {counts['PASS']} tests passed"


def _areas(rows, known, areas):
    lines = ["<table><thead><tr><th>Area<th>Rules<th>Tests<th>Passed<th>Failed</tr></thead>"]
    for area in areas:
        ids = {rule.id for rule in known.values() if rule.area == area}
        mine = [row for row in rows if row["rules"][0]["id"] in ids]
        failed = sum(row["verdict"] == "FAIL" for row in mine)
        passed = sum(row["verdict"] == "PASS" for row in mine)
        shown = f"<b class='v-FAIL'>{failed}</b>" if failed else "0"
        lines.append(
            f"<tr><td>{html.escape(area)}<td>{len(ids)}<td>{len(mine)}<td>{passed}<td>{shown}</tr>",
        )
    return "\n".join([*lines, "</table>"])


def _case(row, known):
    e, rule = html.escape, known[row["rules"][0]["id"]]
    parts = [
        f"<details data-verdict='{row['verdict']}' data-area='{e(rule.area)}'>",
        f"<summary><b class='v-{row['verdict']}'>{row['verdict']}</b><span>{rule.id}</span>",
        f"<span>{e(row['title'])}</span><span class='quiet'>{e(row['suite'])}, {row['seconds']:.2f} s</span></summary>",
        "<div class='body'>",
        *[f"<p><b>{e(link['id'])}.</b> {e(link['quote'])}</p>" for link in row["rules"]],
    ]
    if row["problem"]:
        parts.append(f"<p class='problem'>{e(row['problem'])}</p>")
    if row["checks"]:
        parts.append("<table><thead><tr><th>Checked<th>Expected<th>Actual</tr></thead>")
        for check in row["checks"]:
            mark = "" if check["ok"] else " class='v-FAIL'"
            values = f"<td>{e(check['expected'])}<td{mark}>{e(check['actual'])}"
            parts.append(f"<tr><td>{e(check['what'])}{values}</tr>")
        parts.append("</table>")
    if row["data"]:
        used = [f"{e(key.replace('_', ' '))}: <code>{e(value)}</code>" for key, value in row["data"].items()]
        parts.append(f"<h3>Test data</h3>{'<br>'.join(used)}")
    if row["steps"]:
        parts.append("<h3>Steps</h3><ol>" + "".join(f"<li>{e(step)}</li>" for step in row["steps"]) + "</ol>")
    for entry in row["evidence"]:
        picture = entry["file"].endswith(".png")
        shown = f"<img loading='lazy' alt='Screen at the end of the test' src='{e(entry['file'])}'>" if picture else ""
        parts.append(f"<h3>Evidence</h3><a href='{e(entry['file'])}'>{e(entry['file'])}</a><br>{shown}")
    return "\n".join([*parts, "</div></details>"])


def summary(known, build=config.BUILD):
    """The result in a few lines of Markdown."""
    rows = results.rows(build)
    counts = Counter(row["verdict"] for row in rows)
    lines = [
        f"## {_headline(counts)}",
        "",
        f"{len(known)} rules, {_coverage(rows, known):.0f}% of them tested, {len(rows)} tests.",
        "",
        "| Area | Tests | Passed | Failed | Did not run |",
        "| --- | --- | --- | --- | --- |",
    ]
    for area in dict.fromkeys(rule.area for rule in known.values()):
        ids = {rule.id for rule in known.values() if rule.area == area}
        mine = Counter(row["verdict"] for row in rows if row["rules"][0]["id"] in ids)
        waiting = mine["BLOCKED"] + mine["SKIPPED"]
        lines.append(f"| {area} | {sum(mine.values())} | {mine['PASS']} | {mine['FAIL']} | {waiting} |")
    failed = [row for row in rows if row["verdict"] == "FAIL"]
    if failed:
        lines += ["", "Failed:", ""]
        lines += [f"- {row['rules'][0]['id']}, {row['title']}: {row['problem']}" for row in failed]
    return "\n".join(lines) + "\n"
