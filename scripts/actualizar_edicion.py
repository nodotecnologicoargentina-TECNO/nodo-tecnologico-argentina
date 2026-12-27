#!/usr/bin/env python3
"""Actualiza data/edicion.json con una nueva edición semanal de Nodo Tecnológico Argentina.

Uso local o desde GitHub Actions:
  python3 scripts/actualizar_edicion.py

Por defecto consulta feeds RSS públicos (si hay acceso a red) para sugerir noticias
reales en la categoría "Noticias" y actualiza la fecha y número de edición.
Podés personalizar las fuentes RSS en FEEDS_POR_CATEGORIA o conectar una API de IA
guardando tu clave en GitHub Secrets (nunca en el código).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import re
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "edicion.json"

# Feeds RSS de ejemplo (podés sumar o cambiar por tus fuentes favoritas en español)
FEEDS_POR_CATEGORIA = {
    "Noticias": [
        "https://hipertextual.com/feed",
        "https://www.xataka.com/feedburner.xml",
    ],
    "Ciberseguridad": [
        "https://www.welivesecurity.com/es/rss/",
    ],
}

MESES_ES = [
    "", "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
]


def limpiar_html(texto: str) -> str:
    sin_tags = re.sub(r"<[^>]+>", " ", texto or "")
    limpio = html.unescape(sin_tags)
    return re.sub(r"\s+", " ", limpio).strip()


def obtener_nota_rss(url: str) -> dict | None:
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "NodoTecnologicoArgentinaBot/1.0"},
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            xml_bytes = resp.read()
        root = ET.fromstring(xml_bytes)
        item = root.find(".//item")
        if item is None:
            return None
        titulo = limpiar_html(item.findtext("title", ""))
        descripcion = limpiar_html(item.findtext("description", ""))
        link = (item.findtext("link", "") or "").strip()
        if not titulo:
            return None
        resumen = descripcion[:260].rsplit(" ", 1)[0] + "..." if len(descripcion) > 260 else descripcion
        return {"titulo": titulo, "bajada": resumen, "link": link}
    except Exception as exc:
        print(f"[aviso] No se pudo leer {url}: {exc}")
        return None


def main() -> None:
    with DATA_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)

    hoy = dt.date.today()
    fecha_corta = f"{hoy.day} {MESES_ES[hoy.month]} {hoy.year}"

    nueva_edicion = int(data.get("edicion", 1)) + 1
    data["edicion"] = nueva_edicion
    data["fecha"] = hoy.isoformat()
    data["titulo_edicion"] = f"Edición Semanal #{nueva_edicion:02d} · Ciencia y Tecnología"

    articulos = data.get("articulos", [])

    # Actualiza las categorías que tengan feeds configurados
    for categoria, feeds in FEEDS_POR_CATEGORIA.items():
        nota = None
        for feed_url in feeds:
            nota = obtener_nota_rss(feed_url)
            if nota:
                break
        if not nota:
            continue

        for art in articulos:
            if art.get("categoria") == categoria:
                art["id"] = f"{categoria[:3].lower()}-{hoy.strftime('%Y%m%d')}"
                art["titulo"] = nota["titulo"]
                art["bajada"] = nota["bajada"] or f"Novedad destacada de la semana en {categoria}."
                art["fecha"] = fecha_corta
                art["puntos_clave"] = [
                    f"Seleccionada automáticamente para la Edición #{nueva_edicion:02d}.",
                    "Revisá el enfoque y agregá tu comentario editorial antes de publicar.",
                ]
                art["contenido"] = [
                    nota["bajada"] or nota["titulo"],
                    f"Fuente original: {nota['link']}" if nota["link"] else "Podés ampliar esta nota con tu propio análisis para la comunidad de @nodotech.ar.",
                ]
                art["fuente_url"] = nota["link"]
                print(f"[ok] Actualizada categoría '{categoria}': {nota['titulo']}")
                break

    with DATA_PATH.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"[ok] Guardada {data['titulo_edicion']} en {DATA_PATH}")


if __name__ == "__main__":
    main()
