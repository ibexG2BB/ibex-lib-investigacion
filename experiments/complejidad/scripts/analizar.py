#!/usr/bin/env python3
"""Resume las corridas de resultados/*.csv en tablas (markdown) y figuras.

Uso: python3 scripts/analizar.py   (desde experiments/complejidad)
Salida: resultados/resumen.md y figuras/*.png
"""
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

R, F = "resultados", "figuras"
os.makedirs(F, exist_ok=True)
out = []


def md(df):
    return df.to_markdown(index=False) if hasattr(df, "to_markdown") else df.to_string(index=False)


def geomean(s):
    s = s[s > 0]
    return float(np.exp(np.log(s).mean())) if len(s) else float("nan")


def cargar(p):
    df = pd.read_csv(p)
    for c in ["lb", "ub", "cpu", "nodos", "wall", "nvar", "nctr", "neq", "dag_obj", "dag_ctrs", "timeout"]:
        if c in df:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df["dag"] = df["dag_obj"].fillna(0) + df["dag_ctrs"].fillna(0)
    return df


# ---------------------------------------------------------------- suites
if os.path.exists(f"{R}/suites.csv"):
    s = cargar(f"{R}/suites.csv")
    T = s["timeout"].max()
    orden = ["easy", "medium", "hard", "unsolved"]
    out.append(f"## A. Suites del repositorio (`benchs/optim`), límite {T:.0f} s\n")
    filas = []
    for g in orden:
        d = s[s.grupo == g]
        if d.empty:
            continue
        ok = d[d.estado == "resuelta"]
        filas.append({"suite": g, "instancias": len(d), "resueltas": len(ok),
                      "% resueltas": f"{100*len(ok)/len(d):.0f}%",
                      "timeout": int((d.estado == "timeout").sum()),
                      "otros": int((~d.estado.isin(["resuelta", "timeout"])).sum()),
                      "n medio": f"{d.nvar.mean():.1f}", "n máx": int(d.nvar.max()),
                      "t geo (s, resueltas)": f"{geomean(ok.cpu):.3f}",
                      "nodos mediana (resueltas)": int(ok.nodos.median()) if len(ok) else ""})
    out.append(md(pd.DataFrame(filas)) + "\n")

    otros = s[~s.estado.isin(["resuelta", "timeout"])]
    if len(otros):
        out.append("Corridas que no terminan ni en éxito ni en timeout:\n")
        out.append(md(otros[["grupo", "instancia", "estado", "nvar", "nctr", "cpu"]]) + "\n")

    # resueltas por tamaño
    bins = [0, 5, 10, 20, 50, 10**6]
    etiquetas = ["1-5", "6-10", "11-20", "21-50", ">50"]
    s["tam"] = pd.cut(s.nvar, bins=bins, labels=etiquetas)
    t = s.groupby("tam", observed=False).agg(instancias=("instancia", "count"),
                                              resueltas=("estado", lambda e: int((e == "resuelta").sum())))
    t["% resueltas"] = (100 * t.resueltas / t.instancias.replace(0, np.nan)).round(0)
    ok = s[s.estado == "resuelta"]
    t["t geo (s)"] = ok.groupby("tam", observed=False).cpu.apply(geomean).round(3)
    t["nodos mediana"] = ok.groupby("tam", observed=False).nodos.median()
    out.append("### Tasa de éxito según el número de variables (todas las suites)\n")
    out.append(md(t.reset_index().rename(columns={"tam": "n variables"})) + "\n")

    # tabla por restricciones de igualdad
    s["tiene_eq"] = np.where(s.neq > 0, "con igualdades", "sin igualdades")
    t2 = s.groupby("tiene_eq").agg(instancias=("instancia", "count"),
                                   resueltas=("estado", lambda e: int((e == "resuelta").sum())),
                                   n_medio=("nvar", "mean"))
    t2["% resueltas"] = (100 * t2.resueltas / t2.instancias).round(0)
    out.append("### Igualdades vs. sólo desigualdades\n")
    out.append(md(t2.reset_index().round(1)) + "\n")

    no_res = s[s.estado != "resuelta"].sort_values("nvar")
    out.append("### Instancias no resueltas en el límite\n")
    no_res = no_res.assign(brecha=(no_res.ub - no_res.lb))
    out.append(md(no_res[["grupo", "instancia", "nvar", "nctr", "neq", "dag", "estado", "lb", "ub", "nodos"]]) + "\n")

    # Figura: tiempo vs n
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    colores = {"easy": "#2a9d8f", "medium": "#e9c46a", "hard": "#e76f51", "unsolved": "#6d597a"}
    for g in orden:
        d = s[s.grupo == g]
        ok, no = d[d.estado == "resuelta"], d[d.estado != "resuelta"]
        ax[0].scatter(ok.nvar, ok.cpu.clip(lower=1e-4), s=18, c=colores[g], label=g)
        ax[0].scatter(no.nvar, [T * 1.3] * len(no), s=30, marker="x", c=colores[g])
    ax[0].axhline(T, ls="--", c="gray", lw=0.8)
    ax[0].set(xscale="log", yscale="log", xlabel="número de variables",
              ylabel="tiempo CPU (s)  [x = no resuelta]", title="Tiempo vs. tamaño")
    ax[0].legend()
    for g in orden:
        d = s[(s.grupo == g) & (s.estado == "resuelta")].cpu.sort_values()
        if len(d):
            ax[1].step(np.r_[1e-4, d.values], np.r_[0, np.arange(1, len(d) + 1)], where="post",
                       c=colores[g], label=f"{g} ({len(d)}/{(s.grupo == g).sum()})")
    ax[1].set(xscale="log", xlabel="tiempo CPU (s)", ylabel="instancias resueltas",
              title="Resueltas en función del tiempo")
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(f"{F}/suites_tiempo_vs_n.png", dpi=150)
    out.append(f"![suites](../{F}/suites_tiempo_vs_n.png)\n")

# ---------------------------------------------------------------- familias
if os.path.exists(f"{R}/familias.csv"):
    f = cargar(f"{R}/familias.csv")
    opt = pd.read_csv("instancias/optimos.csv")
    f = f.merge(opt[["instancia", "familia", "n", "f_opt"]], on="instancia", how="left")
    T = f["timeout"].max()
    out.append(f"## B. Familias escalables, límite {T:.0f} s\n")

    # rigor
    ok = f[f.estado == "resuelta"].copy()
    conopt = ok[ok.f_opt.notna()].copy()
    tol = 1e-9 * (1 + conopt.f_opt.abs())
    conopt["encierra"] = (conopt.lb - tol <= conopt.f_opt) & (conopt.f_opt <= conopt.ub + tol)
    mal = conopt[~conopt.encierra]
    out.append(f"**Rigor:** {int(conopt.encierra.sum())}/{len(conopt)} corridas resueltas con óptimo conocido "
               f"encierran f* en [LB, UB].\n")
    if len(mal):
        out.append(md(mal[["instancia", "lb", "ub", "f_opt"]]) + "\n")

    filas = []
    for fam, d in f.groupby("familia", sort=False):
        d = d.sort_values("n")
        r = d[d.estado == "resuelta"]
        nmax = int(r.n.max()) if len(r) else 0
        nfail = d[d.estado != "resuelta"].n.min()
        # ajuste de crecimiento: log10(nodos) ~ a + b n  (exponencial) sobre las resueltas con n>=3
        rr = r[(r.n >= 3) & (r.nodos > 0)]
        b_exp = np.polyfit(rr.n, np.log10(rr.nodos), 1)[0] if len(rr) >= 3 else float("nan")
        b_pol = np.polyfit(np.log10(rr.n), np.log10(rr.nodos), 1)[0] if len(rr) >= 3 else float("nan")
        filas.append({"familia": fam, "n máx resuelto": nmax,
                      "primer n no resuelto": "" if pd.isna(nfail) else int(nfail),
                      "t (s) en n máx": f"{r[r.n == nmax].cpu.iloc[0]:.2f}" if nmax else "",
                      "nodos en n máx": int(r[r.n == nmax].nodos.iloc[0]) if nmax else "",
                      "factor nodos por +1 var": f"{10**b_exp:.2f}",
                      "exponente polinomial": f"{b_pol:.1f}"})
    out.append(md(pd.DataFrame(filas)) + "\n")
    out.append("*factor nodos por +1 var*: 10^pendiente del ajuste log10(nodos) ~ n "
               "(≈1 indica crecimiento sub-exponencial); *exponente polinomial*: pendiente de log(nodos) ~ log(n).\n")

    piv_t = f.pivot_table(index="n", columns="familia", values="cpu", aggfunc="first")
    piv_e = f.pivot_table(index="n", columns="familia", values="estado", aggfunc="first")
    tabla = piv_t.copy().astype(object)
    for c in tabla.columns:
        for i in tabla.index:
            e = piv_e.loc[i, c] if c in piv_e and i in piv_e.index else None
            v = piv_t.loc[i, c]
            tabla.loc[i, c] = (f"{v:.2f}" if e == "resuelta" else
                               {"timeout": "TO", "omitida": "–"}.get(e, str(e)))
    out.append("### Tiempo CPU (s) por familia y tamaño (TO = timeout, – = omitida tras 2 TO)\n")
    out.append(md(tabla.reset_index()) + "\n")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for fam, d in f.groupby("familia", sort=False):
        r = d[d.estado == "resuelta"].sort_values("n")
        ax[0].plot(r.n, r.cpu.clip(lower=1e-4), "o-", ms=3, label=fam)
        ax[1].plot(r.n, r.nodos, "o-", ms=3, label=fam)
    ax[0].axhline(T, ls="--", c="gray", lw=0.8)
    ax[0].set(yscale="log", xlabel="n (variables)", ylabel="tiempo CPU (s)", title="Tiempo vs. n (sólo resueltas)")
    ax[1].set(yscale="log", xlabel="n (variables)", ylabel="nodos (celdas)", title="Nodos vs. n (sólo resueltas)")
    ax[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(f"{F}/familias_escalabilidad.png", dpi=150)
    out.append(f"![familias](../{F}/familias_escalabilidad.png)\n")

# ---------------------------------------------------------------- precisión
if os.path.exists(f"{R}/precision.csv"):
    p = cargar(f"{R}/precision.csv")
    p["eps"] = p.opciones.str.extract(r"-r\s*([0-9.eE+-]+)")[0].astype(float)
    out.append("## C. Sensibilidad a la precisión pedida (`-r`, con `-a` igual)\n")
    piv = p.pivot_table(index="eps", columns="instancia", values="nodos", aggfunc="first")
    est = p.pivot_table(index="eps", columns="instancia", values="estado", aggfunc="first")
    tab = piv.copy().astype(object)
    for c in tab.columns:
        for i in tab.index:
            tab.loc[i, c] = f"{int(piv.loc[i, c])}" if est.loc[i, c] == "resuelta" else "TO"
    out.append("Nodos por precisión relativa pedida:\n")
    out.append(md(tab.sort_index(ascending=False).reset_index()) + "\n")
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for inst, d in p[p.estado == "resuelta"].groupby("instancia"):
        d = d.sort_values("eps")
        ax.plot(d.eps, d.nodos, "o-", ms=3, label=inst)
    ax.set(xscale="log", yscale="log", xlabel="precisión relativa pedida (ε)", ylabel="nodos",
           title="Costo de la precisión")
    ax.invert_xaxis()
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(f"{F}/precision.png", dpi=150)
    out.append(f"![precision](../{F}/precision.png)\n")

with open(f"{R}/resumen.md", "w") as fh:
    fh.write("# Resumen automático de corridas (generado por scripts/analizar.py)\n\n" + "\n".join(out))
print("\n".join(out))
