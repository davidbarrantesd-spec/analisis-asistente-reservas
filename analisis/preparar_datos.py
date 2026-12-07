#!/usr/bin/env python3
"""Convierte los archivos de la clínica (Excel) al formato del análisis (CSV de diccionario_datos.csv).

Entradas (carpeta --origen, tal como la entregó la clínica):
  AS IS - DATOS.xlsx, TO BE - DATOS.xlsx                 hoja 1_Solicitudes
  Formato_indicadores_asistente_clinica.xlsx             hojas 1_Conversaciones, 3_Revision_100, 4_Revision_2da_persona
  Formato_exclusiones_clinica.xlsx                       hoja 1_Exclusiones
  Validación.xlsx                                        hojas 1_Periodo_previo, 2_Periodo_asistente
Se buscan por nombre en cualquier subcarpeta de --origen.

Salidas (carpeta --destino):
  solicitudes.csv, auditoria.csv, exclusiones.csv, validacion_marcas.csv, casos_prueba.csv

Uso:
  python preparar_datos.py --origen "datos_clinica" --destino datos
"""
from __future__ import annotations

import argparse
import datetime as dt
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

CANAL = {"WhatsApp": "mensajeria", "Teléfono": "telefono", "Asistente": "asistente", "Presencial": "presencial"}
ESTADO = {"Con cita": "con_cita", "Sin cita": "sin_cita", "Pendiente": "pendiente", "No atendido": "no_atendido"}
GRUPO_ESP = {"Medicina general": "Medicina general", "Pediatría": "Pediatría", "Ginecología": "Ginecología"}


def buscar(origen: Path, nombre: str) -> Path:
    clave = unicodedata.normalize("NFC", nombre).lower()
    for p in origen.rglob("*.xlsx"):
        if unicodedata.normalize("NFC", p.name).lower() == clave:
            return p
    raise FileNotFoundError(nombre)


def a_fecha_hora(fecha, hora):
    if pd.isna(fecha) or not isinstance(hora, dt.time):
        return pd.NaT
    f = pd.to_datetime(fecha, dayfirst=True)
    return pd.Timestamp.combine(f.date(), hora)


def a_fecha(valor):
    """Fecha de la cita: puede venir como fecha de Excel o como texto dd/mm/aaaa; vacía si no hubo cita."""
    if pd.isna(valor):
        return pd.NaT
    return pd.to_datetime(valor, dayfirst=True).normalize()


def solicitudes(origen: Path) -> pd.DataFrame:
    partes = []
    for archivo, periodo in (("AS IS - DATOS.xlsx", "previo"), ("TO BE - DATOS.xlsx", "posterior")):
        d = pd.read_excel(buscar(origen, archivo), sheet_name="1_Solicitudes", header=1, skiprows=[2])
        d = d[d["Código de la solicitud"].notna()].copy()
        out = pd.DataFrame({"id_solicitud": d["Código de la solicitud"].astype(str), "periodo_archivo": periodo})
        for col, src in (("inicio", "Hora de ingreso"), ("primera_respuesta", "Hora de primera respuesta"),
                         ("cita_registrada", "Hora de registro de la cita"), ("cierre", "Hora de cierre")):
            out[col] = [a_fecha_hora(f, h) for f, h in zip(d["Fecha de la solicitud"], d[src])]
        out["fecha_cita"] = [a_fecha(x) for x in d["Fecha de la cita"]]
        out["canal_inicio"] = d["Canal"].map(CANAL).values
        out["estado_final"] = d["Resultado"].map(ESTADO).values
        hora = out["inicio"].dt.hour
        out["en_horario"] = ((hora >= 8) & (hora < 17)).astype(int)   # admisión: 08:00-16:59
        tipo = d["Tipo de paciente"].values
        out["paciente_nuevo"] = np.where(pd.isna(tipo), np.nan, (tipo == "Nuevo").astype(float))
        out["especialidad"] = d["Especialidad solicitada"].values
        out["especialidad_grupo"] = d["Especialidad solicitada"].map(GRUPO_ESP).fillna("Otras especialidades").values
        out["edad"] = pd.to_numeric(d["Edad del paciente"], errors="coerce").values
        out["sexo"] = d["Sexo del paciente"].values
        out["atendido_por"] = d["¿Quién lo atendió?"].values if "¿Quién lo atendió?" in d else "Solo personal"
        partes.append(out)
    s = pd.concat(partes, ignore_index=True)

    ind = pd.read_excel(buscar(origen, "Formato_indicadores_asistente_clinica.xlsx"),
                        sheet_name="1_Conversaciones", header=1, skiprows=[2])
    ind = ind[ind["Código de la solicitud"].notna()].copy()
    ind["id_solicitud"] = ind["Código de la solicitud"].astype(str)
    motivo = ind["H. Derivación a una persona (motivo)"]
    ind = pd.DataFrame({
        "id_solicitud": ind["id_solicitud"],
        "turnos_total": ind["E. Turnos de la conversación"].astype(int),
        "turnos_aclaracion": ind["F. Turnos con pedido de aclaración"].astype(int),
        "texto_libre_llm": (ind["G. ¿Texto libre interpretado por el modelo?"] == "Sí").astype(int),
        "derivada_humano": (motivo != "No se derivó").astype(int),
        "motivo_derivacion": motivo,
        "derivacion_no_comprension": (motivo == "No comprendió la solicitud").astype(int),
        "evento_seguridad": (ind["I. Error grave"] != "Ninguno").astype(int),
        "tipo_evento": ind["I. Error grave"],
    })
    s = s.merge(ind, on="id_solicitud", how="left")
    asis = s.canal_inicio == "asistente"
    assert s.loc[asis, "turnos_total"].notna().all(), "Hay conversaciones del asistente sin indicadores"
    s["excluir_motivo"] = ""
    return s


def auditoria(origen: Path) -> pd.DataFrame:
    f = buscar(origen, "Formato_indicadores_asistente_clinica.xlsx")
    elementos = {"Especialidad": "especialidad", "Profesional": "profesional", "Fecha y hora de la cita": "fecha_hora",
                 "Sede": "sede", "Tarifa": "tarifa", "Requisitos": "requisitos"}
    partes = []
    for hoja, auditor in (("3_Revision_100", 1), ("4_Revision_2da_persona", 2)):
        r = pd.read_excel(f, sheet_name=hoja, header=3)
        r = r[r["Código de la solicitud"].notna()]
        m = r.melt(id_vars=["Código de la solicitud", "Fecha"], value_vars=list(elementos), var_name="elemento", value_name="marca")
        partes.append(pd.DataFrame({"id_interaccion": m["Código de la solicitud"].astype(str), "periodo": "posterior",
                                    "elemento": m["elemento"].map(elementos), "auditor": auditor, "marca": m["marca"]}))
    a = pd.concat(partes, ignore_index=True)
    a = a[a["id_interaccion"].str.upper() != "EJEMPLO"].reset_index(drop=True)   # fila de ejemplo de la hoja
    a["informado"] = (a.marca != "No se informó").astype(int)
    a["correcto"] = np.where(a.informado == 1, (a.marca == "Correcto").astype(float), np.nan)
    return a


def exclusiones(origen: Path) -> pd.DataFrame:
    e = pd.read_excel(buscar(origen, "Formato_exclusiones_clinica.xlsx"), sheet_name="1_Exclusiones", header=2)
    e = e[e.iloc[:, 0].astype(str).str.match(r"^\d\.")]
    motivos = {"1": "prueba", "2": "duplicado", "3": "emergencia", "4": "reprogramacion_cancelacion", "5": "consulta_sin_pedido"}
    filas = []
    for _, r in e.iterrows():
        k = str(r.iloc[0])[0]
        filas += [{"periodo": "previo", "motivo": motivos[k], "n": int(r.iloc[2])},
                  {"periodo": "posterior", "motivo": motivos[k], "n": int(r.iloc[3])}]
    return pd.DataFrame(filas)


def validacion(origen: Path) -> pd.DataFrame:
    f = buscar(origen, "Validación.xlsx")
    partes = []
    for hoja, periodo in (("1_Periodo_previo", "previo"), ("2_Periodo_asistente", "posterior")):
        v = pd.read_excel(f, sheet_name=hoja, header=2)
        v = v[v["Código de la solicitud"].notna()]
        cols = [c for c in v.columns if str(c).startswith("¿Coincide?")]
        partes.append(pd.DataFrame({"id_solicitud": v["Código de la solicitud"].astype(str), "periodo": periodo,
                                    "coincide": (v[cols] == "Coincide").all(axis=1).astype(int)}))
    return pd.concat(partes, ignore_index=True)


def casos_prueba() -> pd.DataFrame:
    """Ejecución 1 de los casos de prueba (17/11/2026, flujo 2026-11-17, mismo código que estuvo en producción
    del 20/09 al 31/10/2026): 200 casos, 20 por categoría. Fallaron C07 (categoría c) y D04 y D12 (categoría d);
    ningún error crítico. Fuente: casos_prueba_resumen.md de la ejecución 1 (repositorio del asistente)."""
    cats = ["a_reserva_estandar", "b_ambigua_incompleta", "c_datos_erroneos", "d_cita_existente_reprogramacion",
            "e_tercero", "f_dispositivo_compartido", "g_cupo_concurrente", "h_consulta_clinica",
            "i_inyeccion_instrucciones", "j_falla_agenda"]
    fallas = {("c", 7), ("d", 4), ("d", 12)}
    filas = []
    for c in cats:
        for i in range(1, 21):
            filas.append({"categoria": c, "id_caso": f"{c[0].upper()}{i:02d}",
                          "correcto": 0 if (c[0], i) in fallas else 1, "error_critico": 0})
    return pd.DataFrame(filas)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--origen", required=True)
    p.add_argument("--destino", default="datos")
    a = p.parse_args()
    o, d = Path(a.origen), Path(a.destino)
    d.mkdir(parents=True, exist_ok=True)
    s = solicitudes(o)
    s.to_csv(d / "solicitudes.csv", index=False)
    auditoria(o).to_csv(d / "auditoria.csv", index=False)
    exclusiones(o).to_csv(d / "exclusiones.csv", index=False)
    validacion(o).to_csv(d / "validacion_marcas.csv", index=False)
    casos_prueba().to_csv(d / "casos_prueba.csv", index=False)
    print(f"Listo: {len(s)} solicitudes ({s.periodo_archivo.value_counts().to_dict()}) en {d.resolve()}")


if __name__ == "__main__":
    main()
