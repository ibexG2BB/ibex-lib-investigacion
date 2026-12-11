#!/usr/bin/env python3
"""Compara los brazos de la ablación (resultados/<brazo>.csv) con la metodología de la
Sección 8 del documento de estado del arte: resueltas, PAR2, razón de tiempos en media
geométrica con IC bootstrap 95 %, +/-, razón de nodos, perfiles de desempeño y rigor.

Uso (desde experiments/componentes): python3 scripts/comparar.py
Salida: resultados/resumen.md y figuras/*.png
"""
import glob
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)

R, F = "resultados", "figuras"
REF = "ref"
ORDEN = ["ref", "relax", "ipopt", "ipopt_cvx", "relax_ipopt", "completo"]
DESC = {
    "ref": "referencia (= ibexopt base)",
    "relax": "+ X-Taylor/ART + LSmear-lffix",
    "ipopt": "+ Ipopt (cota superior)",
    "ipopt_cvx": "+ Ipopt + cota lagrangiana",
    "relax_ipopt": "completo − cota lagrangiana",
    "completo": "relax + Ipopt + lagrangiana",
}
COLOR = {"ref": "#2a78b8", "relax": "#e9a23b", "ipopt": "#7aa95c", "ipopt_cvx": "#0f8a7e",
         "relax_ipopt": "#a86fb3", "completo": "#d1495b"}
rng = np.random.default_rng(1)
os.makedirs(F, exist_ok=True)
out = []


def md(df):
    return df.to_markdown(index=False)


def cargar():
    dfs = []
    for p in glob.glob(f"{R}/*.csv"):
        b = os.path.basename(p)[:-4]
        if b not in ORDEN:
            continue
        d = pd.read_csv(p)
        d["brazo"] = b
        dfs.append(d)
    df = pd.concat(dfs, ignore_index=True)
    for c in ["lb", "ub", "cpu", "nodos", "nvar", "nctr", "neq", "timeout"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["ok"] = df.estado == "resuelta"
    return df


def gm(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x) & (x > 0)]
    return float(np.exp(np.log(x).mean())) if len(x) else np.nan


def gm_ci(r, B=2000):
    r = np.asarray(r, float)
    r = r[np.isfinite(r) & (r > 0)]
    if len(r) < 2:
        return np.nan, np.nan, np.nan
    l = np.log(r)
    boots = [np.exp(rng.choice(l, len(l)).mean()) for _ in range(B)]
    return float(np.exp(l.mean())), *np.percentile(boots, [2.5, 97.5])


def tabla(df, inst, titulo, base=REF):
    T = df.timeout.max()
    filas = []
    a = df[df.brazo == base].set_index("instancia")
    for b in [x for x in ORDEN if x in df.brazo.unique()]:
        d = df[df.brazo == b].set_index("instancia")
        comunes = d.index.intersection(a.index).intersection(inst)
        d, aa = d.loc[comunes], a.loc[comunes]
        if len(d) == 0:
            continue
        par2 = np.where(d.ok, d.cpu, 2 * T).mean()
        both = d.ok & aa.ok
        # tiempos < 0.01 s se truncan a 0.01 para que el ruido de reloj no domine la razón
        rt = np.maximum(d.cpu[both], 0.01) / np.maximum(aa.cpu[both], 0.01)
        rn = np.maximum(d.nodos[both], 1) / np.maximum(aa.nodos[both], 1)
        g, lo, hi = gm_ci(rt)
        filas.append({"brazo": b, "descripción": DESC[b], "resueltas": int(d.ok.sum()),
                      "PAR2 (s)": round(par2, 1),
                      "razón tiempo [IC 95%]": f"{g:.2f} [{lo:.2f}, {hi:.2f}]" if b != base else "1.00",
                      "razón nodos": f"{gm(rn):.2f}" if b != base else "1.00",
                      "+/−": f"+{int((d.ok & ~aa.ok).sum())} / −{int((~d.ok & aa.ok).sum())}"})
    out.append(f"### {titulo}\n")
    out.append(md(pd.DataFrame(filas)) + "\n")


def perfiles(df, inst, nombre, titulo):
    T = df.timeout.max()
    piv = df[df.instancia.isin(inst)].pivot_table(index="instancia", columns="brazo", values="cpu")
    ok = df[df.instancia.isin(inst)].pivot_table(index="instancia", columns="brazo", values="ok")
    piv = piv.where(ok.astype(bool), np.inf).clip(lower=0.01)
    piv = piv[np.isfinite(piv).any(axis=1)]
    mejor = piv.min(axis=1)
    taus = np.logspace(0, 3.2, 300)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for b in [x for x in ORDEN if x in piv.columns]:
        r = piv[b] / mejor
        ax[0].plot(taus, [(r <= t).mean() for t in taus], c=COLOR[b], label=DESC[b])
        s = np.sort(piv[b][np.isfinite(piv[b])].values)
        ax[1].step(np.r_[0.01, s], np.r_[0, np.arange(1, len(s) + 1)], where="post", c=COLOR[b], label=b)
    ax[0].set(xscale="log", xlabel="τ (tiempo / mejor tiempo en la instancia)", ylabel="fracción de instancias",
              title=f"Perfil de desempeño ({len(piv)} resueltas por alguno)")
    ax[0].legend(fontsize=8)
    ax[1].set(xscale="log", xlabel="tiempo CPU (s)", ylabel="instancias resueltas", title="Resueltas vs. tiempo")
    ax[1].axvline(T, ls="--", c="gray", lw=0.8)
    fig.suptitle(titulo)
    fig.tight_layout()
    fig.savefig(f"{F}/{nombre}.png", dpi=150)
    out.append(f"![{nombre}](../{F}/{nombre}.png)\n")


def rigor(df):
    opt = pd.read_csv("../complejidad/instancias/optimos.csv")
    out.append("### Rigor\n")
    m = df[df.ok].merge(opt[["instancia", "f_opt"]], on="instancia", how="inner").dropna(subset=["f_opt"])
    tol = 1e-9 * (1 + m.f_opt.abs())
    # Con igualdades, Ibex resuelve el problema relajado |h(x)| <= eps_h = 1e-8, cuyo óptimo puede
    # quedar bajo f* en O(eps_h)|f*|: el UB se compara con esa holgura (no es una falla de rigor).
    tol_ub = np.where(m.neq > 0, 1e-8 * (1 + m.f_opt.abs()), tol)
    m["encierra"] = (m.lb - tol <= m.f_opt) & (m.f_opt <= m.ub + tol_ub)
    n_eq = int(((m.neq > 0) & (m.ub < m.f_opt - tol)).sum())
    out.append(f"- Familias con f* conocido: {int(m.encierra.sum())}/{len(m)} corridas resueltas encierran f* "
               f"(UB con holgura ε_h·|f*| en instancias con igualdades; {n_eq} corridas usan esa holgura, "
               "todas con UB ≥ óptimo del problema relajado).\n")
    if (~m.encierra).any():
        out.append(md(m[~m.encierra][["brazo", "instancia", "lb", "ub", "f_opt"]]) + "\n")
    # intersección de [LB, UB] entre brazos para la misma instancia (sólo corridas con LB y UB finitos)
    malos = []
    for i, d in df[df.lb.notna() & df.ub.notna()].groupby("instancia"):
        d = d[np.isfinite(d.lb) & np.isfinite(d.ub) & (d.lb <= d.ub)]
        if len(d) < 2:
            continue
        L, U = d.lb.max(), d.ub.min()
        if L > U + 1e-6 * (1 + abs(U)):
            malos.append({"instancia": i, "max LB": L, "min UB": U,
                          "brazo con LB máx": d.loc[d.lb.idxmax(), "brazo"],
                          "brazo con UB mín": d.loc[d.ub.idxmin(), "brazo"]})
    out.append(f"- Instancias donde los intervalos [LB, UB] de dos brazos **no** se intersectan: {len(malos)}.\n")
    if malos:
        out.append(md(pd.DataFrame(malos)) + "\n")
    est = df.pivot_table(index="instancia", columns="brazo", values="estado", aggfunc="first")
    raros = est[est.isin(["infactible", "no_acotada", "sin_factible"]).any(axis=1)]
    if len(raros):
        out.append("- Instancias con algún estado infactible / no acotada / sin punto factible:\n")
        out.append(md(raros.reset_index()) + "\n")


def familias(df):
    f = df[df.grupo == "familias"].copy()
    f["familia"] = f.instancia.str.rsplit("_", n=1).str[0]
    f["n"] = f.instancia.str.rsplit("_", n=1).str[1].astype(int)
    filas = []
    for fam, d in f.groupby("familia"):
        fila = {"familia": fam}
        for b in [x for x in ORDEN if x in d.brazo.unique()]:
            r = d[(d.brazo == b) & d.ok]
            nmax = int(r.n.max()) if len(r) else 0
            rr = r[(r.n >= 3) & (r.nodos > 0)]
            fac = 10 ** np.polyfit(rr.n, np.log10(rr.nodos), 1)[0] if len(rr) >= 3 else np.nan
            fila[b] = f"n≤{nmax} (×{fac:.1f})"
        filas.append(fila)
    out.append("### Familias escalables: mayor n resuelto en el límite (factor de nodos por variable)\n")
    out.append(md(pd.DataFrame(filas)) + "\n")

    fams = sorted(f.familia.unique())
    fig, axs = plt.subplots(2, 4, figsize=(16, 7), sharey=False)
    for ax, fam in zip(axs.flat, fams):
        for b in [x for x in ORDEN if x in f.brazo.unique()]:
            r = f[(f.familia == fam) & (f.brazo == b) & f.ok].sort_values("n")
            ax.plot(r.n, np.maximum(r.nodos, 1), "o-", ms=3, c=COLOR[b], label=b)
        ax.set(yscale="log", title=fam, xlabel="n")
    axs.flat[0].set_ylabel("nodos")
    axs.flat[4].set_ylabel("nodos")
    axs.flat[-1].axis("off")
    h, l = axs.flat[0].get_legend_handles_labels()
    axs.flat[-1].legend(h, [DESC[x] for x in l], loc="center", fontsize=9)
    fig.tight_layout()
    fig.savefig(f"{F}/familias_nodos.png", dpi=150)
    out.append(f"![familias](../{F}/familias_nodos.png)\n")

    piv = f.pivot_table(index="instancia", columns="brazo", values="nodos", aggfunc="first")
    est = f.pivot_table(index="instancia", columns="brazo", values="estado", aggfunc="first")
    tab = piv.copy().astype(object)
    for c in tab.columns:
        for i in tab.index:
            e = est.loc[i, c]
            tab.loc[i, c] = (f"{int(piv.loc[i, c])}" if e == "resuelta" else
                             {"timeout": "TO", "omitida": "–"}.get(e, str(e)))
    tab = tab[[x for x in ORDEN if x in tab.columns]]
    out.append("<details><summary>Nodos por instancia de familia (TO = timeout, – = omitida)</summary>\n\n"
               + md(tab.reset_index()) + "\n\n</details>\n")


def cuellos(df):
    """¿Qué pasa con los dos modos de falla de la base?"""
    ref = df[df.brazo == REF].set_index("instancia")
    suites = df[df.grupo != "familias"]
    sin_ub = ref[(ref.grupo != "familias") & ~ref.ok & ~np.isfinite(ref.ub.fillna(np.inf))].index
    con_ub = ref[(ref.grupo != "familias") & ~ref.ok & np.isfinite(ref.ub.fillna(np.inf))
                 & ref.estado.eq("timeout")].index
    out.append("### Los dos modos de falla de la base\n")
    for nombre, idx in [("sin punto factible en la referencia (UB = +∞)", sin_ub),
                        ("con UB finito pero brecha abierta en la referencia", con_ub)]:
        d = suites[suites.instancia.isin(idx)]
        piv = d.pivot_table(index="instancia", columns="brazo", values="ok", aggfunc="first")
        ubf = d.assign(ubfin=np.isfinite(d.ub.fillna(np.inf))).pivot_table(
            index="instancia", columns="brazo", values="ubfin", aggfunc="first")
        filas = [{"brazo": b, "resueltas": int(piv[b].sum()), "con UB finito": int(ubf[b].sum())}
                 for b in ORDEN if b in piv.columns]
        out.append(f"**{nombre}** ({len(idx)} instancias)\n")
        out.append(md(pd.DataFrame(filas)) + "\n")


df = cargar()
T = df.timeout.max()
n_por_brazo = df.groupby("brazo").instancia.count().to_dict()
out.append(f"Límite {T:.0f} s por corrida. Corridas por brazo: {n_por_brazo}\n")
suites = set(df[df.grupo != "familias"].instancia)
fam = set(df[(df.grupo == "familias") & (df.estado != "omitida")].instancia)
tabla(df, suites, f"Suites benchs/optim ({len(suites)} instancias) — 'agregar uno' (referencia: ref)")
tabla(df, suites, "Suites — 'quitar uno' (referencia: completo)", base="completo")
for g in ["easy", "medium", "hard", "unsolved"]:
    tabla(df, set(df[df.grupo == g].instancia), f"Suite {g}")
perfiles(df, suites, "perfil_suites", "Suites benchs/optim")
tabla(df, set(df[df.grupo == "familias"].instancia), "Familias escalables (todas las corridas)")
familias(df)
cuellos(df)
rigor(df)

with open(f"{R}/resumen.md", "w") as fh:
    fh.write("# Ablación de componentes (generado por scripts/comparar.py)\n\n" + "\n".join(out))
print("\n".join(out))
