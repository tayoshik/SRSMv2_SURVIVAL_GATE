#!/usr/bin/env python3
"""ARH Stage A plots as dependency-free SVG (evidence summaries, not statistical tests).
Reads ARH_STAGE_A_V2_RESULT.json; writes PLOTS/*.svg. v2 copy of ../arh_plots.py: only the input file name and the E04 title changed."""
import json
from pathlib import Path

COL = {"S_STAR": "#d62728", "SF2": "#9467bd", "T_LOCAL": "#1f77b4", "T_GLOBAL": "#2ca02c"}
ARMS = tuple(COL)


def line_chart(path, title, xlabels, series, ylabel="accuracy", ymin=0.0, ymax=1.0):
    W, H, L, R, T, B = 560, 340, 60, 150, 40, 50
    pw, ph = W - L - R, H - T - B
    n = len(xlabels)
    X = lambda i: L + (pw * i / max(1, n - 1))
    Y = lambda v: T + ph * (1 - (v - ymin) / (ymax - ymin))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="11">',
         f'<rect width="{W}" height="{H}" fill="white"/>', f'<text x="{L}" y="22" font-size="13">{title}</text>',
         f'<line x1="{L}" y1="{T + ph}" x2="{L + pw}" y2="{T + ph}" stroke="#333"/>',
         f'<line x1="{L}" y1="{T}" x2="{L}" y2="{T + ph}" stroke="#333"/>']
    for k in range(6):
        v = ymin + (ymax - ymin) * k / 5
        s.append(f'<text x="{L - 8}" y="{Y(v) + 4}" text-anchor="end">{v:.1f}</text>')
        s.append(f'<line x1="{L}" y1="{Y(v)}" x2="{L + pw}" y2="{Y(v)}" stroke="#eee"/>')
    for i, xl in enumerate(xlabels):
        s.append(f'<text x="{X(i)}" y="{T + ph + 18}" text-anchor="middle">{xl}</text>')
    s.append(f'<text x="{L - 45}" y="{T + ph / 2}" transform="rotate(-90 {L - 45} {T + ph / 2})">{ylabel}</text>')
    for j, (name, vals) in enumerate(series.items()):
        c = COL.get(name.split(" ")[0], "#555")
        pts = " ".join(f"{X(i)},{Y(v)}" for i, v in enumerate(vals) if v is not None)
        dash = ' stroke-dasharray="5,3"' if "unreach" in name else ""
        s.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2"{dash}/>')
        for i, v in enumerate(vals):
            if v is not None:
                s.append(f'<circle cx="{X(i)}" cy="{Y(v)}" r="3" fill="{c}"/>')
        s.append(f'<line x1="{W - R + 10}" y1="{T + 14 * j + 6}" x2="{W - R + 30}" y2="{T + 14 * j + 6}" stroke="{c}" stroke-width="2"{dash}/>')
        s.append(f'<text x="{W - R + 35}" y="{T + 14 * j + 10}">{name}</text>')
    s.append("</svg>")
    Path(path).write_text("\n".join(s), encoding="utf-8")


def main():
    d = json.load(open("ARH_STAGE_A_V2_RESULT.json"))["tasks"]
    out = Path("PLOTS"); out.mkdir(exist_ok=True)

    def by_level(task, fam="ALL"):
        lv = {k: v for k, v in d[task]["levels"].items() if k.startswith(fam + "|")}
        keys = sorted(lv, key=lambda k: float(k.split("|")[1]))
        return [k.split("|")[1] for k in keys], {a: [lv[k]["metric"][a] for k in keys] for a in ARMS}

    x, s = by_level("E01"); line_chart(out / "E01_accuracy_vs_distance.svg", "E01 long-range cause: accuracy vs distance", x, s)
    x, s = by_level("E06"); line_chart(out / "E06_accuracy_vs_distance.svg", "E06 insufficient evidence: 3-way accuracy vs distance", x, s)
    for fam in ("RANDOM", "HARD"):
        x, s = by_level("E05", fam)
        line_chart(out / f"E05_accuracy_vs_distractors_{fam}.svg", f"E05 {fam} distractors: accuracy vs count", x, s)
    x, s = by_level("E09"); line_chart(out / "E09_accuracy_vs_length.svg", "E09 sparse salient: accuracy vs total length", x, s)
    ab = d["E06"]["abstention"]
    line_chart(out / "E06_false_certainty.svg", "E06 false certainty on INSUFFICIENT items (lower is better)",
               ["false certainty"], {a: [ab[a]["false_certainty"]] for a in ARMS}, ylabel="rate")
    tasks = list(d)
    pooled = {a: [sum(v["metric"][a] for v in d[t]["levels"].values()) / len(d[t]["levels"]) for t in tasks] for a in ARMS}
    line_chart(out / "four_arm_comparison.svg", "Mean level metric per task (v2: E04 length-matched)", tasks, pooled)
    for task in ("E01", "E09"):
        st = d[task]["renewal_strata"]["S_STAR"]
        series = {f"{a} reachable": [st["reachable"][a]] for a in ARMS}
        series.update({f"{a} unreach.": [st["unreachable"][a]] for a in ARMS})
        line_chart(out / f"{task}_renewal_on_off.svg", f"{task}: accuracy in S* renewal-reachable vs unreachable strata",
                   ["stratum"], series)
    print(sorted(p.name for p in out.iterdir()))


if __name__ == "__main__":
    main()
