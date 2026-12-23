"""F6-0: common code for the descriptive diagnosis of hs108 and pricing050 (after F5-2).

Read-only: it only reads logs that already exist (F5-2 logged runs, and F4-1 / F4-2 logs for bearing and launch)
and the F5-2 RESULT lines. It never runs IBEX and changes nothing.

Log formats, read from the source of the frozen binary (commit 54b3911b6, experiments/lsmear_f4/freeze_v2n.txt):
- e1 (src/bisector/ibex_BisectionLog.cpp): one row per bisection; `path` = how the variable was chosen
  (1 LSmear LP, 2 SSR unbounded box, 3 SSR LP not optimal or k<2, 4 SSR LP optimal but no winner, 8 V2-N);
  `row` = index of the bisection; `node` = id of the bisected cell; L_id / R_id = ids of its children.
- .dec (src/bisector/ibex_LSmearDualLog.cpp): one row per LSmear decision with an optimal LP (k>=2), with the
  selection of V1, V0, V2 and V3 in THE SAME BOX (v*_win: -1 = no winner); `bis` = e1 row of that bisection.
- .v2n: one row per such decision with the passive V2-N computation (act_case 0: V2 has a winner, 1: no V2 score
  above 1e-10, 2: only y above 1e-10; n_x_above: x variables with V2 > eps_j; n2_win: V2-N choice).
- .v2nvar / .var: per (decision, variable) rows for decisions d < 100 or d % 10 == 0 (systematic sample).
"""
import gzip
import hashlib
import math
import os

import numpy as np
import pandas as pd

D52 = "data/f52"
PATHS = {1: "LSmear (LP)", 2: "SSR: caja no acotada", 3: "SSR: LP no óptimo o k<2", 4: "SSR: LP óptimo sin ganador",
         5: "LF: derivada infinita", 6: "LF: sin variable", 7: "Smear directo", 8: "V2-N (segunda pasada)"}
SSR_PATHS = (2, 3, 4)
SUBPREC = 1e-12          # "sub-precision" width: far below any useful width for these instances (descriptive cut)
BANDS = [-np.inf, -12, -9, -6, -3, 0, np.inf]                       # log10 width bands
BAND_LABELS = ["<1e-12", "1e-12..1e-9", "1e-9..1e-6", "1e-6..1e-3", "1e-3..1", ">=1"]
USED = []                # every input file read (for the manifest)


def _use(path):
    USED.append(path)
    return path


def e1(arm, inst, seed, base=D52, name=None):
    p = _use(f"{base}/{arm}/e1/{name or inst + '__s' + str(seed)}.csv.gz")
    return pd.read_csv(p)


def dual(arm, inst, seed, kind, base=D52, name=None):
    p = _use(f"{base}/{arm}/dual/{name or inst + '__s' + str(seed)}.{kind}.csv.gz")
    return pd.read_csv(p)


def results(paths):
    """RESULT lines (tab-separated key=value) of the given files, as a DataFrame of strings."""
    rows = []
    for p in paths:
        _use(p)
        for l in open(p):
            if l.startswith("RESULT"):
                rows.append(dict(kv.split("=", 1) for kv in l.rstrip("\n").split("\t")[1:] if "=" in kv))
    return pd.DataFrame(rows)


def band(x):
    with np.errstate(divide="ignore"):
        return pd.cut(np.log10(np.asarray(x, float)), BANDS, labels=BAND_LABELS, right=False)


def first_row(mask):
    i = np.flatnonzero(np.asarray(mask))
    return int(i[0]) if len(i) else None


def dives(e):
    """Label each bisection with the id of its dive: a dive continues while the next bisection is a child of the
    previous one (beam search with beamsize 1 = diving, src/cell/ibex_CellBeamSearch.cpp)."""
    node = e.node.to_numpy()
    L = e.L_id.to_numpy()
    R = e.R_id.to_numpy()
    cont = np.zeros(len(e), bool)
    cont[1:] = (node[1:] == L[:-1]) | (node[1:] == R[:-1])
    return np.cumsum(~cont)


def subprec_chains(e, thr=SUBPREC):
    """Maximal runs of consecutive bisections inside one dive whose bisected variable has width < thr."""
    d = dives(e)
    tiny = (e.var_diam < thr).to_numpy()
    out = []
    i = 0
    n = len(e)
    while i < n:
        if not tiny[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and tiny[j + 1] and d[j + 1] == d[i]:
            j += 1
        seg = e.iloc[i:j + 1]
        out.append(dict(start=i, length=j - i + 1, depth0=int(seg.depth.iloc[0]), depth1=int(seg.depth.iloc[-1]),
                        vars="/".join(str(v) for v in seg["var"].value_counts().index[:3]),
                        share_path4=float((seg.path == 4).mean()), share_path3=float((seg.path == 3).mean()),
                        min_var_diam=float(seg.var_diam.min()), max_diam_x0=float(seg.max_diam_x.iloc[0]),
                        y_lb=float(seg.y_lb.iloc[0]), loup=float(seg.loup.iloc[0]),
                        end_status=f"{int(seg.L_status.iloc[-1])}/{int(seg.R_status.iloc[-1])}"))
        i = j + 1
    return pd.DataFrame(out)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def write_manifest(out_dir):
    with open(os.path.join(out_dir, "inputs_sha256.txt"), "w") as f:
        f.write("# F6-0: sha256 of every input read by this script (logs are outside git: data/ of lsmear_f4/f5;\n"
                "# they are in the verified backups of F4 and F5-2).\n")
        for p in sorted(set(USED)):
            f.write(f"{sha256(p)}  {p}\n")


def fmt(x, k=3):
    if x is None:
        return "—"
    if isinstance(x, (float, np.floating)):
        if not math.isfinite(x):
            return str(x)
        if x != 0 and (abs(x) < 1e-3 or abs(x) >= 1e6):
            return f"{x:.{k - 1}e}"
        return f"{x:.{k}f}"
    return str(x)


def md_table(df, floatk=3):
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(fmt(r[c], floatk) for c in cols) + " |")
    return "\n".join(lines)


# ----------------------------------------------------------------- static SVG charts (no plotting library needed)
# Colours: categorical slots 1-2 of the dataviz reference palette (validated adjacent pair), seeds by dash pattern.
COL = {"V1": "#257de0", "V2": "#f47230", "V2-N": "#00b894"}
DASH = {1: "", 2: "", 3: "6,4", 4: "2,3"}
TXT, TXT2, GRID = "#191919", "#666666", "#e3e3e3"


def _ticks(lo, hi, n=5, log=False):
    if log:
        a, b = math.floor(lo), math.ceil(hi)
        step = max(1, int(math.ceil((b - a) / n)))
        return list(range(a, b + 1, step))
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = min((s * mag for s in (1, 2, 2.5, 5, 10) if s * mag >= raw), default=raw)
    t0 = math.ceil(lo / step) * step
    return [t0 + i * step for i in range(int((hi - t0) / step) + 1)]


def _esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg_lines(path, series, title, xlabel, ylabel, w=760, h=420, note=None, xlab=None, ylab=None, hlines=(),
              marks=(), ylim=None, xlim=None, legend="ends"):
    """Static line chart (one y axis). series: dicts(label, x, y, color, dash); values already in plot units
    (pass log10 values for log axes and xlab/ylab formatters for the tick labels). hlines: (y, text) reference
    lines; marks: (x, y, color) points drawn with a white ring. legend="ends": labels at the line ends;
    legend="list": a fixed-order legend at the right (when the line ends coincide)."""
    ml, mr, mt, mb = 74, 170, 52, 56
    pw, ph = w - ml - mr, h - mt - mb
    xs = np.concatenate([np.asarray(s["x"], float) for s in series])
    ys = np.concatenate([np.asarray(s["y"], float) for s in series] + [np.array([t for t, _ in hlines], float)])
    x0, x1 = xlim if xlim else (float(np.nanmin(xs)), float(np.nanmax(xs)))
    y0, y1 = ylim if ylim else (float(np.nanmin(ys)), float(np.nanmax(ys)))
    if y1 <= y0:
        y1 = y0 + 1
    if not ylim:
        pad = 0.04 * (y1 - y0)
        y0, y1 = y0 - pad, y1 + pad
    xlab = xlab or (lambda t: f"{t:g}")
    ylab = ylab or (lambda t: f"{t:g}")
    X = lambda v: ml + (v - x0) / ((x1 - x0) or 1) * pw
    Y = lambda v: mt + ph - (v - y0) / (y1 - y0) * ph
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
         f'font-family="Helvetica, Arial, sans-serif" font-size="12">',
         f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
         f'<text x="{ml}" y="22" font-size="14" font-weight="bold" fill="{TXT}">{_esc(title)}</text>']
    if note:
        o.append(f'<text x="{ml}" y="39" fill="{TXT2}">{_esc(note)}</text>')
    for t in _ticks(y0, y1, 5):
        if y0 <= t <= y1:
            o.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{GRID}"/>')
            o.append(f'<text x="{ml - 6}" y="{Y(t) + 4:.1f}" text-anchor="end" fill="{TXT2}">{ylab(t)}</text>')
    for t in _ticks(x0, x1, 6):
        if x0 <= t <= x1:
            o.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{mt + ph}" y2="{mt + ph + 4}" stroke="{TXT2}"/>')
            o.append(f'<text x="{X(t):.1f}" y="{mt + ph + 18}" text-anchor="middle" fill="{TXT2}">{xlab(t)}</text>')
    for t, txt in hlines:
        o.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{TXT}" stroke-width="1" '
                 f'stroke-dasharray="1,3"/>')
        o.append(f'<text x="{ml + 4}" y="{Y(t) - 5:.1f}" fill="{TXT}">{_esc(txt)}</text>')
    o.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{mt + ph}" y2="{mt + ph}" stroke="{TXT2}"/>')
    o.append(f'<text x="{ml + pw / 2}" y="{h - 14}" text-anchor="middle" fill="{TXT}">{_esc(xlabel)}</text>')
    o.append(f'<text transform="translate(18,{mt + ph / 2}) rotate(-90)" text-anchor="middle" fill="{TXT}">{_esc(ylabel)}</text>')
    ends = []
    for s in series:
        x = np.asarray(s["x"], float)
        y = np.asarray(s["y"], float)
        m = np.isfinite(x) & np.isfinite(y)
        x, y = x[m], y[m]
        if len(x) > 1500:                      # thin long series for file size (keeps first and last point)
            idx = np.unique(np.r_[np.linspace(0, len(x) - 1, 1500).astype(int), len(x) - 1])
            x, y = x[idx], y[idx]
        if not len(x):
            continue
        pts = " ".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in zip(x, y))
        da = f' stroke-dasharray="{s["dash"]}"' if s.get("dash") else ""
        o.append(f'<polyline points="{pts}" fill="none" stroke="{s["color"]}" stroke-width="2" '
                 f'stroke-linejoin="round"{da}/>')
        ends.append([Y(y[-1]), s])
    for mx, my, mc in marks:
        o.append(f'<circle cx="{X(mx):.1f}" cy="{Y(my):.1f}" r="5" fill="{mc}" stroke="#ffffff" stroke-width="2"/>')
    if legend == "list":                          # fixed order, evenly spaced from the top of the plot
        ends = [[mt + 8 + 18 * i, s] for i, (_, s) in enumerate(ends)]
    else:
        ends.sort(key=lambda e: e[0])             # end labels, nudged apart
    for i in range(1, len(ends)):
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
    for yy, s in ends:
        o.append(f'<line x1="{ml + pw + 6}" x2="{ml + pw + 24}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{s["color"]}" '
                 f'stroke-width="2"' + (f' stroke-dasharray="{s["dash"]}"' if s.get("dash") else "") + '/>')
        o.append(f'<text x="{ml + pw + 28}" y="{yy + 4:.1f}" fill="{TXT}">{_esc(s["label"])}</text>')
    o.append("</svg>")
    open(path, "w").write("\n".join(o))


def pow10(t):
    return f"1e{int(round(t))}" if abs(t - round(t)) < 1e-9 else ""


def svg_bars(path, cats, groups, title, ylabel, w=760, h=400, note=None, ymax=None, pct=True):
    """Grouped bars. groups: list of dicts(label, values, color). Values labelled on top (few bars only)."""
    ml, mr, mt, mb = 70, 20, 64, 64
    pw, ph = w - ml - mr, h - mt - mb
    vmax = ymax or max(max(g["values"]) for g in groups) * 1.15 or 1
    Y = lambda v: mt + ph - v / vmax * ph
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
         f'font-family="Helvetica, Arial, sans-serif" font-size="12">',
         f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
         f'<text x="{ml}" y="22" font-size="14" font-weight="bold" fill="{TXT}">{_esc(title)}</text>']
    if note:
        o.append(f'<text x="{ml}" y="38" fill="{TXT2}">{_esc(note)}</text>')
    for t in _ticks(0, vmax, 5):
        if t <= vmax:
            o.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="{GRID}"/>')
            o.append(f'<text x="{ml - 6}" y="{Y(t) + 4:.1f}" text-anchor="end" fill="{TXT2}">'
                     f'{(f"{100 * t:.0f} %" if pct else f"{t:g}")}</text>')
    gw = pw / len(cats)
    bw = min(28, (gw - 12) / len(groups) - 2)
    for ci, c in enumerate(cats):
        cx = ml + gw * ci + gw / 2
        o.append(f'<text x="{cx:.1f}" y="{mt + ph + 18}" text-anchor="middle" fill="{TXT2}">{c}</text>')
        for gi, g in enumerate(groups):
            v = g["values"][ci]
            x = cx - (len(groups) * (bw + 2)) / 2 + gi * (bw + 2)
            hh = max(0.0, mt + ph - Y(v))
            o.append(f'<path d="M{x:.1f},{mt + ph} v{-max(hh - 4, 0):.1f} q0,-4 4,-4 h{bw - 8:.1f} q4,0 4,4 '
                     f'v{max(hh - 4, 0):.1f} z" fill="{g["color"]}"/>' if hh > 4 else
                     f'<rect x="{x:.1f}" y="{mt + ph - hh:.1f}" width="{bw:.1f}" height="{hh:.1f}" fill="{g["color"]}"/>')
            if v > 0:
                o.append(f'<text x="{x + bw / 2:.1f}" y="{mt + ph - hh - 4:.1f}" text-anchor="middle" font-size="10" '
                         f'fill="{TXT}">{(f"{100 * v:.0f}" if pct else f"{v:g}")}</text>')
    o.append(f'<line x1="{ml}" x2="{ml + pw}" y1="{mt + ph}" y2="{mt + ph}" stroke="{TXT2}"/>')
    lx = ml
    for g in groups:
        o.append(f'<rect x="{lx}" y="{h - 22}" width="12" height="12" rx="2" fill="{g["color"]}"/>')
        o.append(f'<text x="{lx + 16}" y="{h - 12}" fill="{TXT}">{g["label"]}</text>')
        lx += 24 + 7 * len(g["label"])
    o.append(f'<text transform="translate(16,{mt + ph / 2}) rotate(-90)" text-anchor="middle" fill="{TXT}">{ylabel}</text>')
    o.append("</svg>")
    open(path, "w").write("\n".join(o))
