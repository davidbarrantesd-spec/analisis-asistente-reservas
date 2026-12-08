#!/usr/bin/env python3
"""Análisis del estudio de serie temporal interrumpida del asistente de reservas (versión 6 del manuscrito).

Produce, a partir de los CSV que genera preparar_datos.py, las cifras de todas las tablas y figuras de
Resultados. Cada función indica la tabla del manuscrito a la que responde.

Uso
---
1) Precisión (Ec. 1):
   python analisis_reservas.py precision --sigma-log 0.924 --n-pre 837 --n-post 1075 --ed 1.5

2) Análisis completo:
   python analisis_reservas.py analizar --datos datos \
       --inicio-pre 2026-08-05 --fin-pre 2026-09-15 --inicio-post 2026-09-20 --fin-post 2026-10-31 \
       [--bootstrap 200] [--semilla 2026] [--salida resultados]

Requisitos: requirements.txt (pandas, numpy, scipy, statsmodels, lifelines, matplotlib, openpyxl, tabulate).
"""
from __future__ import annotations

import argparse
import math
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
import pandas as pd
from scipy import stats

MIN_TIEMPO = 1 / 60  # minutos (1 s); evita log(0)
SEMANAS_NOVEDAD = 2  # A4: semanas iniciales del periodo posterior excluidas


# ----------------------------------------------------------------------------- utilidades
def wilson(k: int, n: int, alpha: float = 0.05):
    if n == 0:
        return (np.nan, np.nan, np.nan)
    from statsmodels.stats.proportion import proportion_confint
    lo, hi = proportion_confint(k, n, alpha=alpha, method="wilson")
    return (k / n, lo, hi)


def fmt(x, d: int = 2) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "—"
    return f"{x:.{d}f}".replace(".", ",")


def fmt_p(p) -> str:
    if p is None or np.isnan(p):
        return "—"
    return "<0,001" if p < 0.001 else fmt(p, 3)


def fmt_ci(est, lo, hi, d: int = 2, pct: bool = False) -> str:
    k = 100 if pct else 1
    return f"{fmt(est * k, d)} ({fmt(lo * k, d)}–{fmt(hi * k, d)})"


def smd(a: pd.Series, b: pd.Series) -> float:
    a, b = a.dropna().astype(float), b.dropna().astype(float)
    if len(a) == 0 or len(b) == 0:
        return np.nan
    if set(np.unique(np.concatenate([a, b]))) <= {0.0, 1.0}:
        p1, p2 = a.mean(), b.mean()
        den = math.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / 2)
    else:
        den = math.sqrt((a.var() + b.var()) / 2)
    return (b.mean() - a.mean()) / den if den > 0 else np.nan


def med_ric(s: pd.Series, d: int = 1) -> str:
    s = s.dropna()
    return f"{fmt(s.median(), d)} ({fmt(s.quantile(.25), d)}–{fmt(s.quantile(.75), d)})" if len(s) else "—"


# ----------------------------------------------------------------------------- precisión
def precision(sigma_log, n_pre, n_post, ed=1.5, alpha=0.05, potencia=0.80) -> float:
    """Razón de tiempos mínima detectable (Ec. 1)."""
    z = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(potencia)
    return math.exp(-z * sigma_log * math.sqrt(1 / n_pre + 1 / n_post) * math.sqrt(ed))


# ----------------------------------------------------------------------------- preparación
def preparar(raw: pd.DataFrame, ini_pre, fin_pre, ini_post, fin_post, censura: str = "cierre") -> pd.DataFrame:
    """Asigna periodo, semana y día del estudio y deriva los desenlaces.

    censura = "cierre": las solicitudes sin cita se censuran al cierre (análisis principal).
    censura = "dia":    se censuran al final del día de la solicitud (A3)."""
    df = raw.copy()
    for c in ["inicio", "primera_respuesta", "cita_registrada", "cierre"]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    df = df[df.inicio.notna()].copy()
    a0, a1 = pd.Timestamp(ini_pre), pd.Timestamp(fin_pre) + pd.Timedelta(days=1)
    b0, b1 = pd.Timestamp(ini_post), pd.Timestamp(fin_post) + pd.Timedelta(days=1)
    df["periodo"] = np.select([(df.inicio >= a0) & (df.inicio < a1), (df.inicio >= b0) & (df.inicio < b1)],
                              ["previo", "posterior"], default="fuera")
    df = df[df.periodo != "fuera"].copy()
    df["post"] = (df.periodo == "posterior").astype(int)
    sem_pre = int(math.ceil((a1 - a0).days / 7))
    dias = np.where(df.post == 0, (df.inicio - a0).dt.days, (df.inicio - b0).dt.days)
    df["semana"] = np.where(df.post == 0, dias // 7, sem_pre + dias // 7).astype(int)
    df["dia"] = np.where(df.post == 0, dias, 1000 + dias).astype(int)       # bloque del bootstrap
    df["semana_post"] = np.where(df.post == 1, df.semana - sem_pre, 0)
    df.attrs["s0"] = sem_pre

    fin_dia = df.inicio.dt.normalize() + pd.Timedelta(days=1)
    reservada = df.cita_registrada.notna()
    fin_cens = df.cierre.fillna(fin_dia) if censura == "cierre" else fin_dia
    df["t_reserva"] = ((df.cita_registrada.where(reservada, fin_cens) - df.inicio).dt.total_seconds() / 60).clip(lower=MIN_TIEMPO)
    df["e_reserva"] = reservada.astype(int)
    resp = df.primera_respuesta.notna()
    df["t_respuesta"] = ((df.primera_respuesta.where(resp, df.cierre.fillna(fin_dia)) - df.inicio).dt.total_seconds() / 60).clip(lower=MIN_TIEMPO)
    df["e_respuesta"] = resp.astype(int)
    df["resuelta"] = reservada.astype(int)
    df["no_resuelta"] = df.estado_final.isin(["no_atendido", "pendiente"]).astype(int)
    df["fin_de_semana"] = (df.inicio.dt.dayofweek >= 5).astype(int)
    df["fuera_horario"] = 1 - df.en_horario.astype(int)
    df["tipo_desconocido"] = df.paciente_nuevo.isna().astype(int)
    # el tipo falta solo en solicitudes sin cita (no se llegó a identificar al paciente): un indicador de
    # dato faltante filtraría el desenlace al modelo, por eso se imputa con la proporción observada
    df["paciente_nuevo"] = df.paciente_nuevo.fillna(df.paciente_nuevo.mean())
    df["remoto"] = (df.canal_inicio != "presencial").astype(int)
    if "fecha_cita" in df:   # días entre la solicitud y la fecha para la que se dio la cita
        df["dias_consulta"] = (pd.to_datetime(df.fecha_cita, errors="coerce") - df.inicio.dt.normalize()).dt.days
    return df


COVS = ["fuera_horario", "fin_de_semana", "paciente_nuevo"]


def covariables(df: pd.DataFrame) -> pd.DataFrame:
    x = df[COVS].astype(float).copy()
    x = pd.concat([x, pd.get_dummies(df.especialidad_grupo, prefix="esp", dtype=float).drop(columns="esp_Medicina general", errors="ignore")], axis=1)
    return x.loc[:, x.std() > 0]


# ----------------------------------------------------------------------------- modelos
def aft_its(df: pd.DataFrame, tcol: str, ecol: str, extra: list[str] | None = None, robust: bool = True):
    """AFT log-normal con tendencia, cambio de nivel y de pendiente (Ec. 2).
    robust=False solo en las réplicas bootstrap, que usan únicamente el coeficiente."""
    from lifelines import LogNormalAFTFitter
    cols = [tcol, ecol, "semana", "post", "semana_post"] + (extra or [])
    d = pd.concat([df[cols], covariables(df)], axis=1).dropna()
    d = d.loc[:, (d.std() > 0) | d.columns.isin([tcol, ecol])]
    m = LogNormalAFTFitter()
    m.fit(d, duration_col=tcol, event_col=ecol, robust=robust)
    return m, d


def coef_rt(m, var: str):
    s = m.summary.loc[("mu_", var)]
    return (math.exp(s["coef"]), math.exp(s["coef lower 95%"]), math.exp(s["coef upper 95%"]), s["p"])


def bootstrap_dias(df: pd.DataFrame, tcol: str, ecol: str, reps: int, semilla: int, var: str = "post", extra=None):
    """IC95 % por bootstrap por bloques de días dentro de cada periodo."""
    if reps <= 0:
        return (np.nan, np.nan)
    rng = np.random.default_rng(semilla)
    grupos = {k: g for k, g in df.groupby("dia")}
    dias = {p: df.loc[df.post == p, "dia"].unique() for p in (0, 1)}
    vals = []
    for _ in range(reps):
        b = pd.concat([grupos[k] for p in (0, 1) for k in rng.choice(dias[p], size=len(dias[p]), replace=True)], ignore_index=True)
        try:
            m, _ = aft_its(b, tcol, ecol, extra, robust=False)
            vals.append(m.summary.loc[("mu_", var), "coef"])
        except Exception:
            continue
    if len(vals) < 0.8 * reps:
        print(f"Aviso: solo {len(vals)} de {reps} réplicas convergieron.", file=sys.stderr)
    return tuple(np.exp(np.percentile(vals, [2.5, 97.5])))


def logit_its(df: pd.DataFrame, ycol: str):
    import statsmodels.api as sm
    x = sm.add_constant(pd.concat([df[["semana", "post", "semana_post"]], covariables(df)], axis=1).astype(float))
    m = sm.GLM(df[ycol].astype(float), x, family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": df["dia"]})
    ci = m.conf_int().loc["post"]
    return math.exp(m.params["post"]), math.exp(ci[0]), math.exp(ci[1]), m.pvalues["post"]


def km_mediana(df: pd.DataFrame, tcol: str, ecol: str):
    from lifelines import KaplanMeierFitter
    from lifelines.utils import median_survival_times
    if len(df) == 0:
        return (np.nan, np.nan, np.nan)
    k = KaplanMeierFitter().fit(df[tcol], df[ecol])
    ci = median_survival_times(k.confidence_interval_)
    return (k.median_survival_time_, ci.iloc[0, 0], ci.iloc[0, 1])


def hodges_lehmann(x, y, reps, semilla):
    rng = np.random.default_rng(semilla)
    est = np.median(np.subtract.outer(y, x))
    boots = [np.median(np.subtract.outer(rng.choice(y, len(y)), rng.choice(x, len(x)))) for _ in range(max(reps, 0))]
    lo, hi = np.percentile(boots, [2.5, 97.5]) if boots else (np.nan, np.nan)
    return math.exp(est), math.exp(lo), math.exp(hi)


def kappa(a, b) -> float:
    a, b = np.asarray(a), np.asarray(b)
    po = (a == b).mean()
    pe = sum((a == k).mean() * (b == k).mean() for k in np.union1d(a, b))
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


# ----------------------------------------------------------------------------- tablas
def tabla_verificacion(casos: pd.DataFrame, umbral: float = 0.95) -> pd.DataFrame:
    """Tabla 3 [OE2]. Criterio: ≥95 % de transacciones correctas en (a)–(g) en conjunto y 0 errores críticos."""
    filas = []
    for cat, g in casos.groupby("categoria", sort=True):
        trans = cat[0] in "abcdefg"
        filas.append((cat, len(g), f"{int(g.correcto.sum())}/{len(g)}" if trans else "—", int(g.error_critico.sum())))
    t = casos[casos.categoria.str[0].isin(list("abcdefg"))]
    k, n = int(t.correcto.sum()), len(t)
    crit = int(casos.error_critico.sum())
    filas.append(("Total (a)–(g)", n, f"{k}/{n}; " + fmt_ci(*wilson(k, n), d=1, pct=True), crit))  # IC de Wilson [B9]
    out = pd.DataFrame(filas, columns=["Categoría", "Casos", "Transacciones correctas", "Errores críticos"])
    out.attrs["cumple"] = (k / n >= umbral) and crit == 0
    return out


def tabla_lineabase(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla 4 [OE1]. Periodo previo por canal."""
    pre = df[df.post == 0]
    grupos = {"Teléfono": pre[pre.canal_inicio == "telefono"], "WhatsApp": pre[pre.canal_inicio == "mensajeria"],
              "Total remoto": pre[pre.remoto == 1], "Presencial (control)": pre[pre.remoto == 0]}
    filas = {}
    for nom, g in grupos.items():
        sem = g.groupby("semana").size()
        r = g.loc[g.e_respuesta == 1, "t_respuesta"]
        filas[nom] = {
            "Solicitudes, n": str(len(g)),
            "Solicitudes por semana, mediana (RIC)": med_ric(sem, 0),
            "Fuera del horario de admisión, %": fmt(100 * g.fuera_horario.mean(), 1),
            "P1. Tiempo hasta la reserva, mediana KM (IC95 %)": fmt_ci(*km_mediana(g, "t_reserva", "e_reserva"), d=1),
            "S1. Primera respuesta, mediana (RIC)": med_ric(r, 1),
            "Sin primera respuesta, n": str(int((g.e_respuesta == 0).sum())),
            "S2. Resolución con cita, % (IC95 %)": fmt_ci(*wilson(int(g.resuelta.sum()), len(g)), d=1, pct=True),
            "S3. No resueltas, % (IC95 %)": fmt_ci(*wilson(int(g.no_resuelta.sum()), len(g)), d=1, pct=True),
            "DE de log P1 (con cita)": fmt(np.log(g.loc[g.e_reserva == 1, "t_reserva"]).std(), 3),
        }
    return pd.DataFrame(filas)


def tabla_balance(df: pd.DataFrame, valid: pd.DataFrame) -> pd.DataFrame:
    """Tabla 5 [OE3]. Solicitudes remotas por periodo."""
    r = df[df.remoto == 1]
    a, b = r[r.post == 0], r[r.post == 1]
    filas = [("Solicitudes remotas analizadas, n", str(len(a)), str(len(b)), "—")]
    for c, nom in [("fuera_horario", "Fuera del horario de admisión, %"), ("fin_de_semana", "Fin de semana, %"),
                   ("paciente_nuevo", "Paciente nuevo, %")]:
        ca, cb = (a[c][a.tipo_desconocido == 0], b[c][b.tipo_desconocido == 0]) if c == "paciente_nuevo" else (a[c], b[c])
        filas.append((nom, fmt(100 * ca.mean(), 1), fmt(100 * cb.mean(), 1), fmt(smd(ca, cb), 2)))
    for esp in ["Medicina general", "Pediatría", "Ginecología", "Otras especialidades"]:
        ia, ib = (a.especialidad_grupo == esp).astype(int), (b.especialidad_grupo == esp).astype(int)
        filas.append((f"Especialidad: {esp}, %", fmt(100 * ia.mean(), 1), fmt(100 * ib.mean(), 1), fmt(smd(ia, ib), 2)))
    filas.append(("Edad, mediana (RIC)", med_ric(a.edad, 0), med_ric(b.edad, 0), fmt(smd(a.edad, b.edad), 2)))
    fa, fb = (a.sexo == "Femenino").astype(int)[a.sexo.notna()], (b.sexo == "Femenino").astype(int)[b.sexo.notna()]
    filas.append(("Sexo femenino, %", fmt(100 * fa.mean(), 1), fmt(100 * fb.mean(), 1), fmt(smd(fa, fb), 2)))
    filas.append(("Datos faltantes: tipo / edad / sexo, n",
                  f"{int(a.tipo_desconocido.sum())} / {int(a.edad.isna().sum())} / {int(a.sexo.isna().sum())}",
                  f"{int(b.tipo_desconocido.sum())} / {int(b.edad.isna().sum())} / {int(b.sexo.isna().sum())}", "—"))
    sa, sb = a.groupby("semana").size(), b.groupby("semana").size()
    filas.append(("Solicitudes remotas por semana, mediana (RIC)", med_ric(sa, 0), med_ric(sb, 0), "—"))
    filas.append(("Solicitudes remotas en la primera / última semana, n",
                  f"{sa.iloc[0]} / {sa.iloc[-1]}", f"{sb.iloc[0]} / {sb.iloc[-1]}", "—"))
    pres = df[df.remoto == 0]
    filas.append(("Solicitudes presenciales por semana, mediana (RIC)", med_ric(pres[pres.post == 0].groupby("semana").size(), 0),
                  med_ric(pres[pres.post == 1].groupby("semana").size(), 0), "—"))
    if "dias_consulta" in df:   # oferta de citas: no cambió si los días hasta la consulta se mantienen
        for nom, g in (("remotas", r), ("presenciales (control)", pres)):
            filas.append((f"Días hasta la consulta, solicitudes {nom} con cita, mediana (RIC)",
                          med_ric(g[g.post == 0].dias_consulta, 0), med_ric(g[g.post == 1].dias_consulta, 0), "—"))
    v = {p: wilson(int(g.coincide.sum()), len(g)) for p, g in valid.groupby("periodo")}
    filas.append(("Solicitudes concordantes con el sistema de origen (30 por periodo), % (IC95 %)",
                  fmt_ci(*v["previo"], d=1, pct=True), fmt_ci(*v["posterior"], d=1, pct=True), "—"))
    return pd.DataFrame(filas, columns=["Característica", "Previo", "Posterior", "DME"])


def tabla_primario(df: pd.DataFrame, reps: int, semilla: int):
    """Tabla 6 [OE3, H1]. Solicitudes remotas."""
    r = df[df.remoto == 1]
    m, d = aft_its(r, "t_reserva", "e_reserva")
    pre_km, post_km = km_mediana(r[r.post == 0], "t_reserva", "e_reserva"), km_mediana(r[r.post == 1], "t_reserva", "e_reserva")
    tend, nivel, pend = coef_rt(m, "semana"), coef_rt(m, "post"), coef_rt(m, "semana_post")
    blo, bhi = bootstrap_dias(r, "t_reserva", "e_reserva", reps, semilla)
    ds = int(r.loc[r.post == 1, "semana_post"].max())
    b2, b3 = m.summary.loc[("mu_", "post"), "coef"], m.summary.loc[("mu_", "semana_post"), "coef"]
    filas = [
        ("Mediana KM, periodo previo (min)", fmt_ci(*pre_km, d=1), "—"),
        ("Mediana KM, periodo posterior (min)", fmt_ci(*post_km, d=1), "—"),
        ("Tendencia semanal previa, exp(β1)", fmt_ci(*tend[:3], d=3), fmt_p(tend[3])),
        ("Cambio de nivel, RT = exp(β2), IC robusto", fmt_ci(*nivel[:3]), fmt_p(nivel[3])),
        ("Cambio de nivel, RT = exp(β2), IC bootstrap por días", fmt_ci(nivel[0], blo, bhi) if reps > 0 else "no calculado", "—"),
        ("Cambio de pendiente, exp(β3)", fmt_ci(*pend[:3], d=3), fmt_p(pend[3])),
        (f"RT al final del periodo posterior (Δs = {ds} semanas)", fmt(math.exp(b2 + b3 * ds)), "—"),
    ]
    out = pd.DataFrame(filas, columns=["Estimación", "Valor (IC95 %)", "p"])
    out.attrs.update(rt=nivel, boot=(blo, bhi), n=len(d))
    return out, m


def tabla_canales(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla 7 [OE3]. Mediana KM del tiempo hasta la reserva y resolución por canal y periodo."""
    filas = []
    for p, nom in ((0, "Previo"), (1, "Posterior")):
        for c, cn in (("mensajeria", "WhatsApp (personal)"), ("asistente", "Asistente"), ("telefono", "Teléfono"), ("presencial", "Presencial")):
            g = df[(df.post == p) & (df.canal_inicio == c)]
            if len(g) == 0:
                continue
            filas.append((nom, cn, str(len(g)), fmt_ci(*km_mediana(g, "t_reserva", "e_reserva"), d=1),
                          med_ric(g.loc[g.e_respuesta == 1, "t_respuesta"], 1),
                          fmt(100 * g.resuelta.mean(), 1), fmt(100 * g.no_resuelta.mean(), 1)))
    return pd.DataFrame(filas, columns=["Periodo", "Canal", "n", "P1, mediana KM (IC95 %)", "S1, mediana (RIC)", "Con cita, %", "No resueltas, %"])


def tabla_secundarios(df: pd.DataFrame, aud: pd.DataFrame) -> pd.DataFrame:
    """Tabla 8 [OE3]. S1–S3 (remotas) y S4 (asistente)."""
    from statsmodels.stats.multitest import multipletests
    from statsmodels.stats.proportion import confint_proportions_2indep
    r = df[df.remoto == 1]
    a, b = r[r.post == 0], r[r.post == 1]
    m1, _ = aft_its(r, "t_respuesta", "e_respuesta")
    s1 = coef_rt(m1, "post")
    s2, s3 = logit_its(r, "resuelta"), logit_its(r, "no_resuelta")
    ph = multipletests([s1[3], s2[3], s3[3]], method="holm")[1]
    filas = [("S1. Primera respuesta, mediana KM (IC95 %) (min)", fmt_ci(*km_mediana(a, "t_respuesta", "e_respuesta"), d=1),
              fmt_ci(*km_mediana(b, "t_respuesta", "e_respuesta"), d=1), "RT " + fmt_ci(*s1[:3], d=3), fmt_p(ph[0]))]
    for nom, col, est, p in (("S2. Resolución con cita, %", "resuelta", s2, ph[1]), ("S3. No resueltas, %", "no_resuelta", s3, ph[2])):
        lo, hi = confint_proportions_2indep(int(b[col].sum()), len(b), int(a[col].sum()), len(a), method="newcomb", compare="diff")
        filas.append((nom, fmt(100 * a[col].mean(), 1), fmt(100 * b[col].mean(), 1),
                      f"OR {fmt_ci(*est[:3])}; dif. {fmt(100*(b[col].mean()-a[col].mean()),1)} pp ({fmt(100*lo,1)} a {fmt(100*hi,1)})", fmt_p(p)))
    p1 = aud[aud.auditor == 1]
    inf = p1[p1.informado == 1]
    acc = wilson(int(inf.correcto.sum()), len(inf))
    filas.append(("S4. Exactitud: datos informados correctos, % (IC95 %)", "sin registros", f"{int(inf.correcto.sum())}/{len(inf)}; " + fmt_ci(*acc, d=1, pct=True), "—", "—"))
    conv = p1.groupby("id_interaccion").apply(lambda g: int(((g.informado == 1) & (g.correcto == 0)).sum() == 0), include_groups=False)
    filas.append(("S4. Conversaciones sin ningún dato incorrecto, % (IC95 %)", "sin registros", fmt_ci(*wilson(int(conv.sum()), len(conv)), d=1, pct=True), "—", "—"))
    piv = aud.pivot_table(index=["id_interaccion", "elemento"], columns="auditor", values="marca", aggfunc="first").dropna()
    filas.append(("S4. Concordancia entre revisoras (20 conversaciones, 120 datos): acuerdo; kappa", "—",
                  f"{fmt(100*(piv[1]==piv[2]).mean(),1)} %; κ = {fmt(kappa(piv[1], piv[2]), 2)}", "—", "—"))
    return pd.DataFrame(filas, columns=["Desenlace", "Previo", "Posterior", "Efecto ajustado (IC95 %)", "p (Holm)"])


def tabla_exactitud(aud: pd.DataFrame) -> pd.DataFrame:
    """Tabla S2 [S4]. Exactitud por elemento informativo (primera revisora)."""
    p1 = aud[aud.auditor == 1]
    filas = []
    for el, g in p1.groupby("elemento", sort=False):
        inf = g[g.informado == 1]
        filas.append((el, int(inf.correcto.sum()), int((inf.correcto == 0).sum()), int((g.informado == 0).sum()),
                      fmt_ci(*wilson(int(inf.correcto.sum()), len(inf)), d=1, pct=True)))
    return pd.DataFrame(filas, columns=["Elemento", "Correcto", "Incorrecto", "No se informó", "Exactitud, % (IC95 %)"])


def tabla_equidad(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla S4 [B3]. Uso del asistente por grupo de edad y sexo (periodo posterior, solicitudes remotas)."""
    post = df[(df.post == 1) & (df.remoto == 1)].copy()
    post["inicio_asistente"] = (post.canal_inicio == "asistente").astype(int)
    post["grupo_edad"] = pd.cut(post.edad, [-1, 17, 29, 44, 59, 200], labels=["<18", "18–29", "30–44", "45–59", "60 o más"])
    post["grupo_sexo"] = post.sexo
    filas = []
    for var, nom in (("grupo_edad", "Edad en años"), ("grupo_sexo", "Sexo")):
        for nivel, g in post.groupby(var, observed=True):
            k, n = int(g.inicio_asistente.sum()), len(g)
            filas.append((nom, str(nivel), n, k, fmt_ci(*wilson(k, n), d=1, pct=True)))
        falta = post[post[var].isna()]
        if len(falta):
            k, n = int(falta.inicio_asistente.sum()), len(falta)
            filas.append((nom, "Sin dato", n, k, fmt_ci(*wilson(k, n), d=1, pct=True)))
        tab = pd.crosstab(post[var].dropna(), post.loc[post[var].notna(), "inicio_asistente"])
        chi2, pv, gl, _ = stats.chi2_contingency(tab)
        filas.append((nom, f"Prueba χ² de homogeneidad (gl = {gl})", "", "", f"χ² = {fmt(chi2, 2)}; p " + ("< 0,001" if pv < 0.001 else "= " + fmt(pv, 3))))
    k, n = int(post.inicio_asistente.sum()), len(post)
    filas.append(("Total", "Solicitudes remotas del periodo posterior", n, k, fmt_ci(*wilson(k, n), d=1, pct=True)))
    return pd.DataFrame(filas, columns=["Variable", "Grupo", "Solicitudes remotas, n", "Iniciadas en el asistente, n", "Iniciadas en el asistente, % (IC95 %)"])


TIEMPOS_CIF = (10, 30, 60, 120)   # minutos desde el inicio de la solicitud


def riesgos_competitivos(df: pd.DataFrame) -> dict:
    """Incidencia acumulada (Aalen-Johansen) de cita y de cierre sin cita, solicitudes remotas por periodo [B4].
    Evento 1 = cita registrada; evento 2 = cierre sin cita (evento competitivo); 0 = censura (abierta)."""
    from lifelines import AalenJohansenFitter
    r = df[df.remoto == 1].copy()
    r["tipo_evento"] = np.where(r.e_reserva == 1, 1, np.where(r.cierre.notna(), 2, 0))
    out = {}
    for p in (0, 1):
        g = r[r.post == p]
        for ev in (1, 2):
            aj = AalenJohansenFitter(seed=2026, calculate_variance=True)
            aj.fit(g.t_reserva, g.tipo_evento, event_of_interest=ev)
            out[(p, ev)] = (aj.cumulative_density_.iloc[:, 0], aj.confidence_interval_, len(g), int((g.tipo_evento == 0).sum()))
    return out


def tabla_riesgos_competitivos(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla S5 [B4]: incidencia acumulada (%) con IC95 % a 10, 30, 60 y 120 minutos y al final del seguimiento."""
    cif = riesgos_competitivos(df)

    def en(t, p, ev):
        s, ci, *_ = cif[(p, ev)]
        i = s.index[s.index <= t]
        if len(i) == 0:
            return "0,0"
        j = i[-1]
        return fmt_ci(s.loc[j], ci.loc[j].iloc[0], ci.loc[j].iloc[1], d=1, pct=True)
    filas = [(f"{t} min", en(t, 0, 1), en(t, 1, 1), en(t, 0, 2), en(t, 1, 2)) for t in TIEMPOS_CIF]
    filas.append(("Al final del seguimiento", en(1e9, 0, 1), en(1e9, 1, 1), en(1e9, 0, 2), en(1e9, 1, 2)))
    n = {p: cif[(p, 1)][2] for p in (0, 1)}
    cens = {p: cif[(p, 1)][3] for p in (0, 1)}
    filas.append(("n (censuradas)", f"{n[0]} ({cens[0]})", f"{n[1]} ({cens[1]})", f"{n[0]} ({cens[0]})", f"{n[1]} ({cens[1]})"))
    return pd.DataFrame(filas, columns=["Tiempo desde el inicio", "Cita: previo", "Cita: posterior",
                                        "Cierre sin cita: previo", "Cierre sin cita: posterior"])


def carga_trabajo(df: pd.DataFrame) -> pd.DataFrame:
    """Horas de personal liberadas [B5]. El tiempo de atención humana por solicitud de WhatsApp del periodo previo
    (de la primera respuesta al cierre) se multiplica por las conversaciones del asistente sin intervención humana.
    Es un tiempo transcurrido: si el personal atendía varios chats a la vez, sobrestima el trabajo activo."""
    w = df[(df.post == 0) & (df.canal_inicio == "mensajeria")]
    m = ((w.cierre - w.primera_respuesta).dt.total_seconds() / 60).dropna()
    media, ee = m.mean(), m.std(ddof=1) / math.sqrt(len(m))
    t = stats.t.ppf(0.975, len(m) - 1)
    lo, hi = media - t * ee, media + t * ee
    a = df[(df.post == 1) & (df.canal_inicio == "asistente")]
    n_sin = int((a.derivada_humano.fillna(0) == 0).sum())
    semanas = int(df.loc[df.post == 1, "semana_post"].nunique())
    filas = [
        ("Solicitudes de WhatsApp del periodo previo con primera respuesta y cierre, n", f"{len(m)} de {len(w)}"),
        ("Atención humana por solicitud (primera respuesta al cierre), minutos, media (IC95 %)", fmt_ci(media, lo, hi, d=1)),
        ("Atención humana por solicitud, minutos, mediana (RIC)", med_ric(m)),
        ("Conversaciones del asistente sin intervención humana, n", f"{n_sin} de {len(a)}"),
        ("Horas de personal liberadas en el periodo posterior (IC95 %)", fmt_ci(n_sin * media / 60, n_sin * lo / 60, n_sin * hi / 60, d=1)),
        (f"Horas de personal liberadas por semana ({semanas} semanas) (IC95 %)",
         fmt_ci(n_sin * media / 60 / semanas, n_sin * lo / 60 / semanas, n_sin * hi / 60 / semanas, d=1)),
    ]
    return pd.DataFrame(filas, columns=["Indicador", "Valor"])


def tabla_muestra(df: pd.DataFrame, aud: pd.DataFrame) -> pd.DataFrame:
    """Comparación de la muestra auditada con las 915 conversaciones (representatividad)."""
    asis = df[df.canal_inicio == "asistente"].copy()
    asis["en_muestra"] = asis.id_solicitud.astype(str).isin(set(aud.id_interaccion.astype(str))).astype(int)
    filas = []
    for var, nom in (("semana", "Semana del estudio"), ("estado_final", "Resultado"), ("fuera_horario", "Fuera de horario")):
        tab = pd.crosstab(asis[var], asis.en_muestra)
        chi2, p, _, _ = stats.chi2_contingency(tab)
        filas.append((nom, fmt(chi2, 2), int((tab.shape[0] - 1)), fmt_p(p)))
    return pd.DataFrame(filas, columns=["Variable", "χ²", "gl", "p"])


def tabla_implementacion(df: pd.DataFrame) -> pd.DataFrame:
    """Tabla 9 [OE4]. Periodo posterior."""
    post = df[(df.post == 1) & (df.remoto == 1)]
    asis = post[post.canal_inicio == "asistente"]
    sem = post.groupby("semana").apply(lambda g: (g.canal_inicio == "asistente").mean(), include_groups=False)
    sin_h = int(((asis.resuelta == 1) & (asis.atendido_por == "Solo el asistente")).sum())
    mot = asis[asis.derivada_humano == 1].motivo_derivacion.value_counts().to_dict()
    filas = [
        ("I1. Alcance: solicitudes remotas iniciadas en el asistente, %", f"{len(asis)}/{len(post)}; " + fmt_ci(*wilson(len(asis), len(post)), d=1, pct=True)),
        ("I1. Alcance en la primera y la última semana, %", f"{fmt(100*sem.iloc[0],1)} / {fmt(100*sem.iloc[-1],1)}"),
        ("I1. Solicitudes del asistente fuera del horario de admisión, %", fmt_ci(*wilson(int(asis.fuera_horario.sum()), len(asis)), d=1, pct=True)),
        ("I2. Conversaciones con cita sin intervención humana, %", f"{sin_h}/{len(asis)}; " + fmt_ci(*wilson(sin_h, len(asis)), d=1, pct=True)),
        ("I2. Conversaciones derivadas a una persona, % (motivos)", fmt_ci(*wilson(int(asis.derivada_humano.sum()), len(asis)), d=1, pct=True)
         + "; " + "; ".join(f"{k}: {v}" for k, v in mot.items())),
        ("I3a. Conversaciones con texto libre interpretado por el LLM, %", fmt_ci(*wilson(int(asis.texto_libre_llm.sum()), len(asis)), d=1, pct=True)),
        ("I3b. Turnos por conversación, mediana (RIC)", med_ric(asis.turnos_total, 0)),
        ("I3b. Turnos con pedido de aclaración, %", f"{int(asis.turnos_aclaracion.sum())}/{int(asis.turnos_total.sum())}; "
         + fmt_ci(*wilson(int(asis.turnos_aclaracion.sum()), int(asis.turnos_total.sum())), d=1, pct=True)),
        ("I3b. Conversaciones con al menos un pedido de aclaración, %", fmt_ci(*wilson(int((asis.turnos_aclaracion > 0).sum()), len(asis)), d=1, pct=True)),
        ("I3c. Derivaciones por falta de comprensión, %", fmt_ci(*wilson(int(asis.derivacion_no_comprension.sum()), len(asis)), d=2, pct=True)),
        ("I4. Errores graves en producción, n (tipo); % (IC95 %)",
         f"{int(asis.evento_seguridad.sum())} ({', '.join(asis.loc[asis.evento_seguridad == 1, 'tipo_evento'].astype(str))}); "
         + fmt_ci(*wilson(int(asis.evento_seguridad.sum()), len(asis)), d=2, pct=True)),
    ]
    return pd.DataFrame(filas, columns=["Indicador", "Valor"])


def tabla_sensibilidad(raw: pd.DataFrame, fechas: dict, reps: int, semilla: int) -> pd.DataFrame:
    """Tabla 10 [OE3]: A1–A5 y controles negativos C1–C2."""
    import statsmodels.api as sm
    df = preparar(raw, **fechas)
    r = df[df.remoto == 1]
    filas = []
    m, d = aft_its(r, "t_reserva", "e_reserva")
    filas.append(("Principal (Ec. 2), remotas", fmt_ci(*coef_rt(m, "post")[:3]), fmt_p(coef_rt(m, "post")[3]), len(d)))
    res = r[r.e_reserva == 1]
    w = res.groupby("semana").agg(y=("t_reserva", lambda s: np.median(np.log(s))), post=("post", "max"),
                                  semana_post=("semana_post", "max")).reset_index()
    ols = sm.OLS(w["y"], sm.add_constant(w[["semana", "post", "semana_post"]].astype(float))).fit(cov_type="HAC", cov_kwds={"maxlags": 1})
    ci = ols.conf_int().loc["post"]
    filas.append(("A1. Regresión segmentada semanal, Newey-West", fmt_ci(math.exp(ols.params["post"]), math.exp(ci[0]), math.exp(ci[1])), fmt_p(ols.pvalues["post"]), f"{len(w)} semanas"))
    hl = hodges_lehmann(np.log(res.loc[res.post == 0, "t_reserva"].values), np.log(res.loc[res.post == 1, "t_reserva"].values), reps, semilla)
    filas.append(("A2. Solo con cita, Hodges-Lehmann (razón)", fmt_ci(*hl), "—", len(res)))
    dd = preparar(raw, **fechas, censura="dia")
    m3, d3 = aft_its(dd[dd.remoto == 1], "t_reserva", "e_reserva")
    filas.append(("A3. Sin cita censuradas al final del día", fmt_ci(*coef_rt(m3, "post")[:3]), fmt_p(coef_rt(m3, "post")[3]), len(d3)))
    r4 = r[~((r.post == 1) & (r.semana_post < SEMANAS_NOVEDAD))]
    m4, d4 = aft_its(r4, "t_reserva", "e_reserva")
    filas.append((f"A4. Sin las primeras {SEMANAS_NOVEDAD} semanas del periodo posterior", fmt_ci(*coef_rt(m4, "post")[:3]), fmt_p(coef_rt(m4, "post")[3]), len(d4)))
    r5 = r[r.fuera_horario == 0]
    m5, d5 = aft_its(r5, "t_reserva", "e_reserva")
    filas.append(("A5. Solo dentro del horario de admisión", fmt_ci(*coef_rt(m5, "post")[:3]), fmt_p(coef_rt(m5, "post")[3]), len(d5)))
    # A6: serie interrumpida comparativa con la serie presencial como control
    df["post_remoto"] = df.post * df.remoto
    df["semana_remoto"] = df.semana * df.remoto
    df["semana_post_remoto"] = df.semana_post * df.remoto
    m6, d6 = aft_its(df, "t_reserva", "e_reserva", ["remoto", "semana_remoto", "post_remoto", "semana_post_remoto"])
    filas.append(("A6. Serie comparativa: remotas frente a presencial (razón de RT)", fmt_ci(*coef_rt(m6, "post_remoto")[:3]), fmt_p(coef_rt(m6, "post_remoto")[3]), len(d6)))
    for c, nom in (("telefono", "C1. Control negativo: solo teléfono"), ("presencial", "C2. Control negativo: solo presencial")):
        g = df[df.canal_inicio == c]
        mc, dc = aft_its(g, "t_reserva", "e_reserva")
        filas.append((nom, fmt_ci(*coef_rt(mc, "post")[:3]), fmt_p(coef_rt(mc, "post")[3]), len(dc)))
    return pd.DataFrame(filas, columns=["Análisis", "RT (IC95 %)", "p", "n"])


# ----------------------------------------------------------------------------- figuras
def figuras(df: pd.DataFrame, salida: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from lifelines import KaplanMeierFitter
    AZUL, NARANJA, TXT, TXT2 = "#257de0", "#f47230", "#191919", "#666666"
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
                         "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False})
    from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
    tk = [0.5, 1, 2, 5, 10, 20, 50, 100, 200]
    s0 = df.attrs.get("s0", 6)
    # Figuras 4 y 5: en español (PNG, manuscrito) y en inglés (TIFF RGB a 300 ppp, envío a Frontiers) [B7]
    TEXTOS = {
        "es": dict(dec=",", pre="Periodo previo (WhatsApp y teléfono)", post="Periodo con asistente (asistente y teléfono)",
                   x_km="Minutos desde el inicio de la solicitud (escala logarítmica)", y_km="Proporción aún sin cita",
                   rem="Solicitudes remotas", pres="Solicitudes presenciales (control)", ini="Inicio del asistente (20/09/2026)",
                   x_s=f"Semana del estudio (1–{s0}: previo; {s0 + 1}–{2 * s0}: con asistente)",
                   y_s="Mediana semanal del tiempo\nhasta la reserva (min, escala log)"),
        "en": dict(dec=".", pre="Pre-assistant period (WhatsApp and telephone)", post="Assistant period (assistant and telephone)",
                   x_km="Minutes from the start of the request (log scale)", y_km="Proportion still without an appointment",
                   rem="Remote requests", pres="In-person requests (control)", ini="Assistant launch (20 Sep 2026)",
                   x_s=f"Study week (1–{s0}: pre-assistant; {s0 + 1}–{2 * s0}: with assistant)",
                   y_s="Weekly median time to\nbooking (min, log scale)"),
    }

    def guardar(fig, ruta: Path) -> None:
        if ruta.suffix == ".tiff":
            import io
            from PIL import Image
            buf = io.BytesIO(); fig.savefig(buf, format="png", dpi=300); buf.seek(0)
            Image.open(buf).convert("RGB").save(ruta, dpi=(300, 300), compression="tiff_lzw")
        else:
            fig.savefig(ruta, dpi=300)
        plt.close(fig)

    r = df[df.remoto == 1]
    for idioma, f4, f5 in (("es", "figura_km.png", "figura_serie.png"), ("en", "Figure4.tiff", "Figure5.tiff")):
        L = TEXTOS[idioma]
        num = (lambda v, d=1: fmt(v, d)) if idioma == "es" else (lambda v, d=1: f"{v:.{d}f}")
        fig, ax = plt.subplots(figsize=(6.5, 3.8))
        for p, nom, col in ((0, L["pre"], AZUL), (1, L["post"], NARANJA)):
            g = r[r.post == p]
            k = KaplanMeierFitter().fit(g.t_reserva, g.e_reserva)
            sf = k.survival_function_.iloc[:, 0]
            ax.step(sf.index, sf.values, where="post", color=col, lw=2, label=f"{nom}, n = {len(g)}")
        ax.set_xscale("log"); ax.set_xlim(0.5, 300)
        ax.xaxis.set_major_locator(FixedLocator(tk)); ax.xaxis.set_major_formatter(FixedFormatter([num(t) if t < 1 else str(t) for t in tk]))
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlabel(L["x_km"])
        ax.set_ylabel(L["y_km"])
        ax.grid(axis="y", color="#e5e5e5", lw=0.8)
        ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: num(v)))
        fig.tight_layout(); guardar(fig, salida / f4)

        fig, ax = plt.subplots(figsize=(6.5, 3.8))
        for rem, nom, col, mk in ((1, L["rem"], AZUL, "o"), (0, L["pres"], TXT2, "s")):
            g = df[(df.remoto == rem) & (df.e_reserva == 1)]
            w = g.groupby("semana").agg(med=("t_reserva", "median"), post=("post", "max")).reset_index()
            ax.plot(w.semana + 1, w.med, mk, color=col, ms=6, label=nom)
            for p in (0, 1):
                ww = w[w.post == p]
                b = np.polyfit(ww.semana, np.log(ww.med), 1)
                ax.plot(ww.semana + 1, np.exp(np.polyval(b, ww.semana)), "-", color=col, lw=2)
        ax.axvline(s0 + 0.5, color=TXT2, ls="--", lw=1)
        ax.set_yscale("log"); ax.set_xticks(range(1, 2 * s0 + 1))
        ax.set_ylim(2, 100)
        ax.yaxis.set_major_locator(matplotlib.ticker.FixedLocator([2, 5, 10, 20, 50, 100]))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FixedFormatter(["2", "5", "10", "20", "50", "100"]))
        ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.text(s0 + 0.6, 70, L["ini"], color=TXT2, fontsize=8)
        ax.set_xlabel(L["x_s"])
        ax.set_ylabel(L["y_s"])
        ax.grid(axis="y", color="#e5e5e5", lw=0.8); ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 0.08))
        fig.tight_layout(); guardar(fig, salida / f5)

    # Figura S1 [B4]: incidencia acumulada de cita (línea continua) y de cierre sin cita (discontinua)
    cif = riesgos_competitivos(df)
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for p, nom, col in ((0, "Periodo previo", AZUL), (1, "Periodo con asistente", NARANJA)):
        for ev, ls, et in ((1, "-", "cita"), (2, "--", "cierre sin cita")):
            s = cif[(p, ev)][0]
            ax.step(s.index, s.values, where="post", color=col, lw=2, ls=ls, label=f"{nom}: {et}")
    ax.set_xscale("log"); ax.set_xlim(0.5, 300); ax.set_ylim(0, 1)
    ax.xaxis.set_major_locator(FixedLocator(tk)); ax.xaxis.set_major_formatter(FixedFormatter([fmt(t, 1) if t < 1 else str(t) for t in tk]))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Minutos desde el inicio de la solicitud (escala logarítmica)")
    ax.set_ylabel("Incidencia acumulada")
    ax.grid(axis="y", color="#e5e5e5", lw=0.8)
    ax.legend(frameon=False, loc="upper left", ncol=1, fontsize=8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fmt(v, 1)))
    fig.tight_layout(); fig.savefig(salida / "figuraS1_incidencia.png", dpi=300); plt.close(fig)


# ----------------------------------------------------------------------------- principal
def analizar(a) -> None:
    datos, salida = Path(a.datos), Path(a.salida)
    salida.mkdir(parents=True, exist_ok=True)
    raw = pd.read_csv(datos / "solicitudes.csv", dtype={"id_solicitud": str})
    aud = pd.read_csv(datos / "auditoria.csv", dtype={"id_interaccion": str})
    valid = pd.read_csv(datos / "validacion_marcas.csv", dtype={"id_solicitud": str})
    excl = pd.read_csv(datos / "exclusiones.csv")
    casos = pd.read_csv(datos / "casos_prueba.csv")
    fechas = dict(ini_pre=a.inicio_pre, fin_pre=a.fin_pre, ini_post=a.inicio_post, fin_post=a.fin_post)
    df = preparar(raw, **fechas)
    T = {}
    T["tabla3_verificacion"] = tabla_verificacion(casos)
    T["tabla4_lineabase"] = tabla_lineabase(df).reset_index(names="Indicador")
    T["tabla5_balance"] = tabla_balance(df, valid)
    T["tabla6_primario"], m = tabla_primario(df, a.bootstrap, a.semilla)
    T["tabla7_canales"] = tabla_canales(df)
    T["tabla8_secundarios"] = tabla_secundarios(df, aud)
    T["tabla9_implementacion"] = tabla_implementacion(df)
    T["tabla10_sensibilidad"] = tabla_sensibilidad(raw, fechas, a.bootstrap, a.semilla)
    T["tablaS2_exactitud"] = tabla_exactitud(aud)
    T["tablaS3_muestra"] = tabla_muestra(df, aud)
    T["tablaS4_equidad"] = tabla_equidad(df)
    T["tablaS5_riesgos_competitivos"] = tabla_riesgos_competitivos(df)
    T["carga_trabajo"] = carga_trabajo(df)
    flujo = []
    for p in ("previo", "posterior"):
        g = df[df.periodo == p]
        e = excl[excl.periodo == p]
        flujo.append({"periodo": p, "registradas": int(len(g) + e.n.sum()), "excluidas": int(e.n.sum()),
                      "excluidas_por_motivo": "; ".join(f"{r.motivo}: {r.n}" for r in e.itertuples()),
                      "incluidas": len(g), "presenciales_control": int((g.remoto == 0).sum()),
                      "remotas_analizadas": int(g.remoto.sum()),
                      "por_canal": "; ".join(f"{k}: {v}" for k, v in g[g.remoto == 1].canal_inicio.value_counts().items())})
    T["figura3_flujo"] = pd.DataFrame(flujo)
    pre = df[(df.post == 0) & (df.remoto == 1) & (df.e_reserva == 1)]
    sig = float(np.log(pre.t_reserva).std())
    npre, npost = int(((df.post == 0) & (df.remoto == 1)).sum()), int(((df.post == 1) & (df.remoto == 1)).sum())
    T["precision"] = pd.DataFrame([{"sigma_log_previo": round(sig, 3), "n_pre": npre, "n_post": npost, "ED": ed,
                                    "RT_min": round(precision(sig, npre, npost, ed), 3)} for ed in (1.5, 3.0)])
    figuras(df, salida)
    md = ["# Resultados generados por analisis_reservas.py (v6)", "",
          f"Periodos: {a.inicio_pre}–{a.fin_pre} y {a.inicio_post}–{a.fin_post} · Bootstrap: {a.bootstrap} réplicas por días · Semilla: {a.semilla}", "",
          f"Verificación (Tabla 3): cumple criterios = {T['tabla3_verificacion'].attrs['cumple']}", ""]
    for nom, t in T.items():
        t.to_csv(salida / f"{nom}.csv", index=False)
        md += [f"## {nom}", "", t.to_markdown(index=False), ""]
    md += ["## Modelo primario completo (lifelines)", "", "```", m.summary.to_string(), "```"]
    (salida / "resultados.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Listo: {len(T)} tablas y 5 figuras en {salida.resolve()}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("precision", help="Razón de tiempos mínima detectable (Ec. 1)")
    pr.add_argument("--sigma-log", type=float, required=True)
    pr.add_argument("--n-pre", type=int, required=True)
    pr.add_argument("--n-post", type=int, required=True)
    pr.add_argument("--ed", type=float, default=1.5)
    an = sub.add_parser("analizar", help="Análisis completo")
    an.add_argument("--datos", required=True)
    for f in ("inicio-pre", "fin-pre", "inicio-post", "fin-post"):
        an.add_argument(f"--{f}", required=True)
    an.add_argument("--bootstrap", type=int, default=200)
    an.add_argument("--semilla", type=int, default=2026)
    an.add_argument("--salida", default="resultados")
    a = p.parse_args()
    if a.cmd == "precision":
        rt = precision(a.sigma_log, a.n_pre, a.n_post, a.ed)
        print(f"RT mínima detectable = {rt:.3f} (reducción del {100*(1-rt):.1f} %)")
    else:
        analizar(a)


if __name__ == "__main__":
    main()
