#!/usr/bin/env python3
"""Merge axe-core and Lighthouse results into one de-duplicated findings table, and compare before/after.

  python tools/a11y_summary.py findings before     -> Markdown rows for docs/team/08-usability-accessibility.md (8.3)
  python tools/a11y_summary.py compare             -> Markdown before/after table (8.4)

Input : docs/team/evidence/a11y/axe_<label>_<screen>.json      (written by e2e/tests/a11y.spec.ts)
        docs/team/evidence/lighthouse/lighthouse_<label>_<screen>.json (written by e2e/lighthouse.mjs)
An issue found by both tools is counted once: same screen + same rule id + same element (HTML snippet).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AXE_DIR = ROOT / "docs/team/evidence/a11y"
LH_DIR = ROOT / "docs/team/evidence/lighthouse"
SCREENS = ["login", "apply_leave", "my_leave", "approvals"]
LH_FILES = {
    "login": "login_after_signin_dashboard",
    "my_leave": "my_leave_uc1_uc3"
}
IMPACT_RANK = {"critical": 4, "serious": 3, "moderate": 2, "minor": 1, None: 0}
# Screens used by everybody first (login, apply form), then the others.
SCREEN_WEIGHT = {"login": 3, "apply_leave": 3, "my_leave": 2, "approvals": 1}
# Starting point for the "proposed fix" column. Edit the wording to match the element you actually found.
FIX = {
    "color-contrast": "Darken the text colour (or lighten the background) to reach 4.5:1 (3:1 for large text).",
    "button-name": "Give the button visible text or an aria-label.",
    "label": "Associate a visible <label> (or aria-label) with the control.",
    "select-name": "Give the select a visible label or aria-label.",
    "link-name": "Give the link discernible text or an aria-label.",
    "aria-allowed-attr": "Remove the ARIA attribute that is not allowed on this role, or change the role.",
    "aria-required-children": "Add the required child roles (e.g. tabs inside a tablist) or remove the role.",
    "aria-required-parent": "Put the element inside its required parent role.",
    "empty-table-header": "Give the header cell visible text, or hide the column header from the table.",
    "heading-order": "Use heading levels in order (h1, h2, h3) without skipping.",
    "landmark-one-main": "Wrap the main content in one <main> landmark.",
    "region": "Put page content inside landmarks (header, nav, main, footer).",
    "page-has-heading-one": "Add one <h1> that names the page.",
    "document-title": "Add a descriptive <title>.",
    "html-has-lang": "Add lang to <html>.",
    "image-alt": "Add alt text (alt=\"\" if decorative).",
    "meta-viewport": "Allow zoom: remove user-scalable=no / maximum-scale.",
    "tabindex": "Remove positive tabindex values.",
    "scrollable-region-focusable": "Make the scrollable region reachable by keyboard (tabindex=0 and a label).",
}


def norm(text):
    return re.sub(r"\s+", " ", (text or "")).strip()[:70]


def load_axe(label):
    rows = []
    for screen in SCREENS:
        f = AXE_DIR / f"axe_{label}_{screen}.json"
        if not f.exists():
            continue
        for v in json.loads(f.read_text(encoding="utf-8")).get("violations", []):
            for n in v.get("nodes", []):
                rows.append(dict(screen=screen, rule=v["id"], impact=v.get("impact"), help=v.get("help", ""),
                                 selector=" ".join(n.get("target", [])) if isinstance(n.get("target"), list) else str(n.get("target")),
                                 html=norm(n.get("html")), tool="axe"))
    return rows


def load_lighthouse(label):
    rows, scores = [], {}
    for screen in SCREENS:
        if screen not in LH_FILES:
            continue
        f = LH_DIR / f"lighthouse_{label}_{LH_FILES[screen]}.json"
        if not f.exists():
            continue
        lhr = json.loads(f.read_text(encoding="utf-8"))
        scores[screen] = {k: round((c.get("score") or 0) * 100) for k, c in lhr["categories"].items()}
        for cat_id, cat in lhr["categories"].items():
            for ref in cat["auditRefs"]:
                a = lhr["audits"][ref["id"]]
                if a.get("score") is None or a["score"] >= 1 or a.get("scoreDisplayMode") in ("notApplicable", "manual", "informative"):
                    continue
                items = (a.get("details") or {}).get("items") or []
                nodes = [i.get("node") or {} for i in items if isinstance(i, dict)]
                if not any(nodes):
                    rows.append(dict(screen=screen, rule=a["id"], impact=None, help=a["title"], selector="(page)", html="",
                                     tool=f"Lighthouse {cat_id}"))
                for n in nodes:
                    if n:
                        rows.append(dict(screen=screen, rule=a["id"], impact=None, help=a["title"], selector=n.get("selector", ""),
                                         html=norm(n.get("snippet")), tool=f"Lighthouse {cat_id}"))
    return rows, scores

def merge(axe_rows, lh_rows):
    merged = {}
    for r in axe_rows:
        merged[(r["screen"], r["rule"], r["html"])] = dict(r, tools={"axe"})
    for r in lh_rows:
        key = (r["screen"], r["rule"], r["html"])
        if key in merged:
            merged[key]["tools"].add("Lighthouse")
        else:
            merged[key] = dict(r, tools={r["tool"]})
    return list(merged.values())


def priority(row):
    return (IMPACT_RANK[row["impact"]] * 10 + SCREEN_WEIGHT.get(row["screen"], 1), row["screen"])


def findings(label):
    axe_rows = load_axe(label)
    lh_rows, scores = load_lighthouse(label)
    rows = sorted(merge(axe_rows, lh_rows), key=priority, reverse=True)
    print(f"<!-- {len(axe_rows)} axe nodes + {len(lh_rows)} Lighthouse nodes -> {len(rows)} unique issues -->")
    print("| # | Screen | Element | Rule (tool) | Impact | User impact | Proposed fix | Priority |")
    print("|---|---|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        prio = "High" if priority(r)[0] >= 30 else "Medium" if priority(r)[0] >= 20 else "Low"
        sel = r["selector"].replace("|", "\\|")[:80]
        print(f"| {i} | {r['screen']} | `{sel}` | {r['rule']} ({' + '.join(sorted(r['tools']))}) | {r['impact'] or 'n/a'} | "
              f"{r['help']} (EDIT: say who is affected and how) | {FIX.get(r['rule'], 'EDIT')} | {prio} |")
    return scores


def counts(label):
    axe_rows = load_axe(label)
    by = {s: {"critical": 0, "serious": 0, "moderate": 0, "minor": 0} for s in SCREENS}
    for r in axe_rows:
        by[r["screen"]][r["impact"] or "minor"] += 1
    _, scores = load_lighthouse(label)
    return by, scores


def compare():
    b, bs = counts("before")
    a, as_ = counts("after")
    print("| Screen | axe serious+critical before | after | axe total before | after | LH accessibility before | after | LH best-practices before | after | LH SEO before | after |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for s in SCREENS:
        sc = lambda d: d[s]["serious"] + d[s]["critical"]
        tot = lambda d: sum(d[s].values())
        g = lambda d, k: d.get(s, {}).get(k, "n/a")
        print(f"| {s} | {sc(b)} | {sc(a)} | {tot(b)} | {tot(a)} | {g(bs,'accessibility')} | {g(as_,'accessibility')} | "
              f"{g(bs,'best-practices')} | {g(as_,'best-practices')} | {g(bs,'seo')} | {g(as_,'seo')} |")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "findings":
        findings(sys.argv[2] if len(sys.argv) > 2 else "before")
    elif cmd == "compare":
        compare()
    else:
        sys.exit(__doc__)
