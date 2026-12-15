#!/usr/bin/env python3
"""Actualiza data.json con el estado actual de las rutas de Paraguay.

Usa la API de Anthropic con busqueda web. Requiere el secreto ANTHROPIC_API_KEY.
Si algo falla o la validacion no pasa, termina con error y NO modifica data.json.
"""
import json
import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

API_URL = "https://api.anthropic.com/v1/messages"
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
KEY = os.environ.get("ANTHROPIC_API_KEY", "")
DATA_FILE = "data.json"
ESTADOS = {"C", "P", "R", "M"}
CORREDORES = ("PY01", "PY02", "PY03")
CAMPOS = ("n", "d", "t", "e", "o", "x", "y", "f")
FENCE = "\x60" * 3

SYSTEM = (
    "Eres un analista de logistica de combustibles en Paraguay. Mantienes el archivo data.json de un "
    "semaforo de rutas que usan despachadores de cisternas, asi que la exactitud importa mas que la "
    "cantidad: no inventes nada y escribe 'confirmar' en lo dudoso. Investigas con la herramienta de "
    "busqueda web y respondes solo con el JSON pedido."
)

PROMPT = """Fecha y hora actuales en Paraguay: __AHORA__.

Este es el data.json vigente:
<actual>
__ACTUAL__
</actual>

Estructura (JSON valido, claves exactas):
- "actualizado": fecha ISO (AAAA-MM-DD) de hoy.
- "corte": texto (HTML simple permitido) con fecha y hora del corte y las fuentes usadas. Ejemplo: "Corte de informacion: DD/MM/AAAA, HH:MM (informe MOPC de las HH:MM y prensa hasta las HH:MM). Situacion muy cambiante: confirmar con MOPC y Patrulla Caminera antes de cada despacho. Puntos y trazados de rutas en ubicacion aproximada, no aptos para navegacion."
- "aviso": HTML del parrafo de desvios y avisos vigentes del MOPC (empieza con <b>Desvio al Norte anunciado por MOPC:</b> ...). Reescribelo segun los desvios, balsas y avisos vigentes.
- "notas": objeto con PY01, PY02 y PY03: texto (HTML simple, con <b>Decision:</b>) sobre la situacion y la decision de despacho de cada corredor.
- "D": lista de puntos afectados. Cada punto: {"n": correlativo desde 1, "d": departamento, "t": tramo o ruta (empieza por "PYxx" si es ruta nacional), "e": estado, "o": observacion, "x": coordenada x del mapa, "y": coordenada y del mapa, "f": clave de fuente existente en S}. Estados: C = cerrado, P = cerrado a pesados, R = precaucion, M = piquetes.
- "S": objeto clave -> [etiqueta de la fuente con fecha, URL]. Cada "f" de D debe existir aqui. Agrega claves nuevas (una letra o codigo corto unico) para fuentes nuevas.
Coordenadas de un punto nuevo: x = 473 + (longitud + 57.63) * 91.5 e y = 608 - (latitud + 25.28) * 98.5 (decimales, negativas en Paraguay), con un decimal. Si no conoces el lugar con precision, reutiliza las coordenadas de un punto existente del mismo departamento.

Investiga el estado de hoy con la busqueda web: 1) MOPC "Estado de las Rutas" (https://mopc.gov.py/servicios/estado-de-las-rutas/, partes de las 07:00 y 13:00) y https://rutaparaguaya.com/estado-de-rutas/ ; 2) prensa paraguaya del dia (ABC Color, Ultima Hora, La Nacion, Diario HOY, RDN, ADN Digital, Itapua Noticias, 1000 Noticias) sobre rutas cortadas, puentes danados o caidos, tramos anegados, desvios, balsas, piquetes que cierren rutas y reaperturas; 3) Dinatran y Patrulla Caminera si hay avisos. Prioriza fuentes oficiales y del mismo dia.

Reglas estrictas:
(a) Incluye solo lo que respalde una fuente que hayas leido; no inventes tramos, estados ni reaperturas.
(b) Quita un punto solo si una fuente reciente confirma su reapertura; si hay informacion contradictoria, dejalo y escribe "confirmar" en la observacion.
(c) Si la fuente solo dice "reportado", conserva el tono prudente.
(d) Manten nombres de tramo y departamento coherentes con los existentes.
(e) Renumera "n" de 1 a N sin saltos.
(f) Actualiza "actualizado", "corte", "aviso" y "notas" a la fecha y hora actuales.
(g) En S usa solo URLs que aparecieron en los resultados de busqueda (o que ya estaban en el data.json vigente), copiadas exactamente.
(h) Si no hay informacion nueva fiable, conserva los datos vigentes y actualiza solo el corte.

Responde SOLO con el data.json completo y actualizado dentro de <json></json>, sin texto adicional."""


def norm(url):
    return url.split("#")[0].rstrip("/").lower()


def recolectar_urls(contenido, vistas):
    for bloque in contenido:
        if bloque.get("type") == "web_search_tool_result" and isinstance(bloque.get("content"), list):
            for r in bloque["content"]:
                if isinstance(r, dict) and r.get("url"):
                    vistas.add(r["url"])
        for c in bloque.get("citations") or []:
            if isinstance(c, dict) and c.get("url"):
                vistas.add(c["url"])


def turno(messages, vistas):
    """Una vuelta completa (maneja las pausas de la busqueda web). Devuelve el texto final."""
    for _ in range(8):
        cuerpo = {
            "model": MODEL,
            "max_tokens": 16000,
            "system": SYSTEM,
            "messages": messages,
            "tools": [{"type": "web_search_20250305", "name": "web_search", "max_uses": 15}],
        }
        r = requests.post(
            API_URL,
            headers={
                "x-api-key": KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=cuerpo,
            timeout=900,
        )
        if r.status_code != 200:
            sys.exit("Error de la API %s: %s" % (r.status_code, r.text[:600]))
        res = r.json()
        recolectar_urls(res.get("content", []), vistas)
        if res.get("stop_reason") == "pause_turn":
            messages.append({"role": "assistant", "content": res["content"]})
            continue
        if res.get("stop_reason") == "max_tokens":
            sys.exit("La respuesta se corto por max_tokens")
        return "".join(b.get("text", "") for b in res["content"] if b.get("type") == "text")
    sys.exit("Demasiadas pausas de la busqueda")


def extraer(texto, errores):
    hallados = re.findall(r"<json>(.*?)</json>", texto, re.S)
    if not hallados:
        errores.append("No hay un bloque <json>...</json> en la respuesta")
        return None
    s = hallados[-1].strip()
    s = re.sub(r"^" + FENCE + r"(?:json)?\s*|\s*" + FENCE + r"$", "", s)
    try:
        return json.loads(s)
    except json.JSONDecodeError as ex:
        errores.append("JSON invalido: %s" % ex)
        return None


def es_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validar(n, viejo, vistas):
    e = []
    if not isinstance(n, dict):
        return ["La raiz debe ser un objeto"]
    faltan = {"actualizado", "corte", "aviso", "notas", "D", "S"} - set(n)
    if faltan:
        return ["Faltan claves: %s" % sorted(faltan)]
    for k in ("corte", "aviso"):
        if not isinstance(n[k], str) or len(n[k]) < 20:
            e.append("%s debe ser un texto" % k)
    notas = n["notas"]
    if not isinstance(notas, dict) or any(not isinstance(notas.get(k), str) or not notas[k] for k in CORREDORES):
        e.append("notas debe tener texto para PY01, PY02 y PY03")
    S, D = n["S"], n["D"]
    if not isinstance(S, dict) or not S:
        return e + ["S debe ser un objeto no vacio"]
    permitidas = {norm(v[1]) for v in viejo.get("S", {}).values()} | {norm(u) for u in vistas}
    for k, v in S.items():
        if not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) and x for x in v)):
            e.append("S[%s] debe ser [etiqueta, url]" % k)
        elif not v[1].startswith("https://"):
            e.append("S[%s]: la URL debe empezar por https://" % k)
        elif norm(v[1]) not in permitidas:
            e.append("S[%s]: la URL %s no aparecio en la busqueda ni estaba en los datos vigentes" % (k, v[1]))
    if not isinstance(D, list):
        return e + ["D debe ser una lista"]
    for i, p in enumerate(D, 1):
        if not isinstance(p, dict) or set(p) != set(CAMPOS):
            e.append("D[%d] debe tener exactamente los campos %s" % (i, list(CAMPOS)))
            continue
        if p["n"] != i:
            e.append("D[%d]: n debe ser %d" % (i, i))
        for c in ("d", "t", "o"):
            if not isinstance(p[c], str) or not p[c].strip():
                e.append("D[%d]: %s vacio" % (i, c))
        if p["e"] not in ESTADOS:
            e.append("D[%d]: estado invalido" % i)
        if not (es_num(p["x"]) and 0 <= p["x"] <= 800 and es_num(p["y"]) and 0 <= p["y"] <= 850):
            e.append("D[%d]: x debe estar entre 0 y 800 e y entre 0 y 850" % i)
        if p["f"] not in S:
            e.append("D[%d]: la fuente %s no existe en S" % (i, p["f"]))
    previos = len(viejo.get("D", []))
    if previos >= 10 and len(D) < 0.4 * previos:
        e.append("D paso de %d a %d puntos: demasiado brusco, se rechaza" % (previos, len(D)))
    if len(D) > 150:
        e.append("D tiene demasiados puntos")
    return e


def dump(d):
    j = lambda v: json.dumps(v, ensure_ascii=False)
    notas = ",\n".join("%s: %s" % (j(k), j(d["notas"][k])) for k in CORREDORES)
    puntos = ",\n".join(j({c: p[c] for c in CAMPOS}) for p in d["D"])
    fuentes = ",\n".join("%s: %s" % (j(k), j(v)) for k, v in d["S"].items())
    return (
        "{\n"
        + '"actualizado": %s,\n' % j(d["actualizado"])
        + '"corte": %s,\n' % j(d["corte"])
        + '"aviso": %s,\n' % j(d["aviso"])
        + '"notas": {\n%s\n},\n' % notas
        + '"D": [\n%s\n],\n' % puntos
        + '"S": {\n%s\n}\n}\n' % fuentes
    )


def main():
    if not KEY:
        sys.exit("Falta el secreto ANTHROPIC_API_KEY (Settings > Secrets and variables > Actions).")
    ahora = datetime.now(ZoneInfo("America/Asuncion"))
    with open(DATA_FILE, encoding="utf-8") as f:
        actual_txt = f.read()
    viejo = json.loads(actual_txt)
    prompt = PROMPT.replace("__AHORA__", ahora.strftime("%d/%m/%Y %H:%M")).replace("__ACTUAL__", actual_txt)
    messages = [{"role": "user", "content": prompt}]
    vistas = set()
    nuevo = None
    for intento in range(1, 4):
        texto = turno(messages, vistas)
        errores = []
        nuevo = extraer(texto, errores)
        if nuevo is not None:
            errores += validar(nuevo, viejo, vistas)
        if not errores:
            break
        print("Intento %d: la validacion fallo:" % intento)
        for x in errores:
            print(" -", x)
        messages.append({"role": "assistant", "content": texto})
        messages.append(
            {
                "role": "user",
                "content": "El JSON no paso la validacion:\n- "
                + "\n- ".join(errores)
                + "\nCorrigelo y devuelve el data.json completo de nuevo dentro de <json></json>.",
            }
        )
    else:
        sys.exit("No se obtuvo un JSON valido tras 3 intentos; data.json no se modifico.")
    nuevo["actualizado"] = ahora.date().isoformat()
    antes = {(p["d"], p["t"]) for p in viejo["D"]}
    despues = {(p["d"], p["t"]) for p in nuevo["D"]}
    print("Puntos: %d -> %d (nuevos %d, quitados %d)" % (len(antes), len(despues), len(despues - antes), len(antes - despues)))
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        f.write(dump(nuevo))


if __name__ == "__main__":
    main()
