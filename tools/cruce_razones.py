"""Cruce diario: órdenes No completado razonadas en OFS contra autorizaciones de la app.

Uso:
  python3 -m tools.cruce_razones <ofs_nodone.json> <autorizaciones.json> <AAAA-MM-DD>

- ofs_nodone.json: salida de ofsNoDoneDescargar (lista de {ot, recurso, razon, ok}).
- autorizaciones.json: resultado de la función reporte_autorizaciones de la app
  (se descarga desde Chrome, porque este espacio no llega a supabase.co).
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


def filas_para_guardar(res, fecha):
    """Todas las órdenes razonadas en OFS ese día, con lo que pasó en la app y quién respondió."""
    tipos = {"autorizadas": "autorizada", "sin_autorizacion": "sin_autorizacion", "razon_distinta": "razon_distinta",
             "rechazadas_razonadas": "rechazada"}
    return [{"orden": x["orden"], "fecha": fecha, "tecnico": x["tecnico"], "motivo_ofs": x["motivo_ofs"],
             "motivo_app": x.get("motivo_app"), "tipo": tipos[k], "respondio": x.get("autorizo") or x.get("rechazo")}
            for k in tipos for x in res[k]]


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
    ofs_json, aut_json, fecha = argv
    res = cruzar(json.loads(Path(ofs_json).read_text()), json.loads(Path(aut_json).read_text()))
    salida = Path(aut_json).with_name(f"cruce_{fecha}.json")
    salida.write_text(json.dumps(filas_para_guardar(res, fecha), ensure_ascii=False))
    print(resumen(res))
    print(f"Filas para guardar_cruce: {salida}")


if __name__ == "__main__":
    main(sys.argv[1:])
