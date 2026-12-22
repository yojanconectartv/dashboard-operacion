"""Cruce diario: órdenes No completado razonadas en OFS contra autorizaciones de la app.

Uso:
  python3 -m tools.cruce_razones <ofs_nodone.json> <autorizaciones.json> <AAAA-MM-DD> [<Seguimiento Operacion Mes.xlsx>]

- ofs_nodone.json: salida de ofsNoDoneDescargar (lista de {ot, recurso, razon, ok}).
- autorizaciones.json: resultado de la función reporte_autorizaciones de la app
  (se descarga desde Chrome, porque este espacio no llega a supabase.co).
- El Excel del mes (opcional) da el supervisor de cada técnico ese día (hoja Actividades). Si no se
  pasa, se busca "Seguimiento Operacion <Mes>.xlsx" en /mnt/user-data/outputs (el que la tarea de las
  7:10 acaba de guardar) y luego en la copia traída de OneDrive.
Imprime el resumen y escribe cruce_<fecha>.json con las filas para guardar_cruce.
"""
import json
import sys
import unicodedata
from pathlib import Path


def _plano(txt):
    txt = unicodedata.normalize("NFD", str(txt or "").strip().upper())
    return "".join(c for c in txt if unicodedata.category(c) != "Mn")


def _orden(ot):
    return str(ot or "").strip().split("_")[0]


# Los mismos 8 supervisores de la app (tabla supervisores_ibague), para mostrar el nombre igual.
SUPERVISORES = ["Alexander Pedraza", "Darwin Suárez", "Dilmer Castillo Peralta", "Edwar Lozano",
                "Jeisson Edelber Rivas Segovia", "Juan Pablo Forero", "Oscar Pedrozo", "William Reina"]


def _nombre(txt):
    partes = set(_plano(txt).split())
    for s in SUPERVISORES:
        if len(partes & set(_plano(s).split())) >= 2:
            return s
    return " ".join(p.capitalize() for p in str(txt or "").split())


def supervisores_por_orden(excel, fecha):
    """Supervisor de cada orden y de cada técnico en la hoja Actividades, solo del día del cruce."""
    import openpyxl
    ws = openpyxl.load_workbook(excel, read_only=True, data_only=True)["Actividades"]
    filas = ws.iter_rows(values_only=True)
    enc = list(next(filas))
    i_f, i_s, i_o, i_t = (enc.index(c) for c in ("Fecha", "Supervisor", "Orden", "Tecnico"))
    res = {"ordenes": {}, "tecnicos": {}}
    for f in filas:
        dia = f[i_f].strftime("%Y-%m-%d") if hasattr(f[i_f], "strftime") else str(f[i_f] or "")[:10]
        if dia != fecha or not f[i_s]:
            continue
        sup = _nombre(f[i_s])
        if f[i_o] is not None:
            res["ordenes"][str(f[i_o]).split(".")[0].strip()] = sup
        res["tecnicos"][_plano(f[i_t])] = sup
    return res


MESES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre",
         "Octubre", "Noviembre", "Diciembre"]
CARPETAS = [Path("/mnt/user-data/outputs"), Path("/mnt/user-data/uploads/OneDrive - CONECTAR TV SAS")]


def excel_del_mes(fecha, carpetas=CARPETAS):
    nombre = f"Seguimiento Operacion {MESES[int(fecha[5:7]) - 1]}.xlsx"
    for c in carpetas:
        if (Path(c) / nombre).exists():
            return Path(c) / nombre
    return None


def cruzar(no_completados, autorizaciones):
    por_orden = {}
    for a in autorizaciones:
        por_orden.setdefault(str(a["orden"]), []).append(a)
    res = {"sin_autorizacion": [], "razon_distinta": [], "rechazadas_razonadas": [], "autorizadas": []}
    vistos = set()
    for nd in no_completados:
        if not nd.get("ok") or not nd.get("razon"):
            continue
        orden = _orden(nd["ot"])
        if orden in vistos:
            continue
        vistos.add(orden)
        base = {"orden": orden, "tecnico": nd.get("recurso", ""), "motivo_ofs": nd["razon"]}
        sols = por_orden.get(orden, [])
        aut = [s for s in sols if s["estado"] == "autorizada"]
        if aut:
            fila = {**base, "motivo_app": aut[-1]["motivo"], "autorizo": aut[-1].get("respondido_por_nombre")}
            igual = _plano(aut[-1]["motivo"]) == _plano(nd["razon"])
            res["autorizadas" if igual else "razon_distinta"].append(fila)
        elif any(s["estado"] == "rechazada" for s in sols) and not any(s["estado"] == "pendiente" for s in sols):
            rech = [s for s in sols if s["estado"] == "rechazada"][-1]
            res["rechazadas_razonadas"].append({**base, "motivo_app": rech["motivo"],
                                                "rechazo": rech.get("respondido_por_nombre")})
        else:
            res["sin_autorizacion"].append({**base, "motivo_app": sols[-1]["motivo"] if sols else None})
    return res


def filas_para_guardar(res, fecha, supervisores=None):
    """Todas las órdenes razonadas en OFS ese día, con lo que pasó en la app y quién respondió."""
    tipos = {"autorizadas": "autorizada", "sin_autorizacion": "sin_autorizacion", "razon_distinta": "razon_distinta",
             "rechazadas_razonadas": "rechazada"}
    return [{"orden": x["orden"], "fecha": fecha, "tecnico": x["tecnico"], "motivo_ofs": x["motivo_ofs"],
             "motivo_app": x.get("motivo_app"), "tipo": tipos[k], "respondio": x.get("autorizo") or x.get("rechazo"),
             "supervisor": _supervisor(supervisores, x)}
            for k in tipos for x in res[k]]


def _supervisor(sup, x):
    if not sup:
        return None
    return sup["ordenes"].get(x["orden"]) or sup["tecnicos"].get(_plano(x["tecnico"]))


def resumen(res):
    lineas = [f"Razonadas y autorizadas en la app: {len(res['autorizadas'])}",
              f"Razonadas sin autorización: {len(res['sin_autorizacion'])}"]
    lineas += [f"  - {x['orden']} · {x['tecnico']} · {x['motivo_ofs']}" for x in res["sin_autorizacion"]]
    lineas.append(f"Rechazadas en la app pero razonadas en OFS: {len(res['rechazadas_razonadas'])}")
    lineas += [f"  - {x['orden']} · {x['tecnico']} · rechazó {x.get('rechazo') or '—'}" for x in res["rechazadas_razonadas"]]
    lineas.append(f"Razón distinta a la autorizada: {len(res['razon_distinta'])}")
    lineas += [f"  - {x['orden']} · OFS: {x['motivo_ofs']} · app: {x['motivo_app']}" for x in res["razon_distinta"]]
    return "\n".join(lineas)


def main(argv):
    ofs_json, aut_json, fecha = argv[:3]
    excel = argv[3] if len(argv) > 3 else excel_del_mes(fecha)
    sup = None
    if excel:
        try:
            sup = supervisores_por_orden(excel, fecha)
        except Exception as e:  # sin supervisor el cruce igual sirve
            print(f"No pude leer supervisores de {excel}: {e}")
    res = cruzar(json.loads(Path(ofs_json).read_text()), json.loads(Path(aut_json).read_text()))
    salida = Path(aut_json).with_name(f"cruce_{fecha}.json")
    filas = filas_para_guardar(res, fecha, sup)
    salida.write_text(json.dumps(filas, ensure_ascii=False))
    if sup is not None:
        print(f"Órdenes sin supervisor encontrado: {sum(1 for f in filas if not f['supervisor'])}")
    print(resumen(res))
    print(f"Filas para guardar_cruce: {salida}")


if __name__ == "__main__":
    main(sys.argv[1:])
