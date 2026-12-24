"""The defect loop: opened by a failure, closed only by a passing retest, reopened if it comes back."""

import json
import shutil

from . import config, results

SEVERITY = {"P1": "high", "P2": "medium"}


def update(known, build=config.BUILD):
    """Bring the defect list in line with the last run and return it."""
    path = build / "defects.json"
    defects = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    by_test = {defect["test"]: defect for defect in defects}
    for suite in results.load(build):
        for row in suite["rows"]:
            defect, seen = by_test.get(row["id"]), f"version {suite['version']}, {suite['finished']}"
            if row["verdict"] == "FAIL" and defect is None:
                defects.append(_open(row, known, len(defects) + 1, seen, build))
            elif row["verdict"] == "FAIL" and defect["status"] == "closed":
                defect["status"] = "open"
                defect["history"].append(f"reopened, failed again on {seen}")
                defect["evidence"] += _keep(defect["id"], row, len(defect["history"]), build)
            elif row["verdict"] == "PASS" and defect and defect["status"] == "open":
                defect["status"] = "closed"
                defect["history"].append(f"closed, retest passed on {seen}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(defects, ensure_ascii=False, indent=1), encoding="utf-8")
    return defects


def _keep(defect_id, row, step, build):
    """Copy the evidence of a failure, because the next run replaces the original."""
    folder = build / "defects" / defect_id
    folder.mkdir(parents=True, exist_ok=True)
    kept = []
    for entry in row["evidence"]:
        if not (build / entry["file"]).exists():
            continue  # the result gate reports it
        name = entry["file"].rpartition("/")[2]
        kept.append(shutil.copy(build / entry["file"], folder / f"{step}-{name}").relative_to(build).as_posix())
    return kept


def _open(row, known, number, seen, build):
    rule = known[row["rules"][0]["id"]]
    failed = next((check for check in row["checks"] if not check["ok"]), None)
    return {
        "id": f"DEF-{number:03}",
        "status": "open",
        "severity": SEVERITY[rule.priority],
        "title": row["title"],
        "rule": f"{rule.id}: {rule.text}",
        "expected": f"{failed['what']}: {failed['expected']}" if failed else rule.text,
        "actual": f"{failed['what']}: {failed['actual']}" if failed else row["problem"],
        "steps": row["steps"],
        "data": row["data"],
        "evidence": _keep(f"DEF-{number:03}", row, 1, build),
        "test": row["id"],
        "history": [f"opened, failed on {seen}"],
    }
