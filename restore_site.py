#!/usr/bin/env python3
"""Restaura el estado previo (status.json + mapas) desde el sitio ya publicado en GitHub Pages.

Reemplaza a download_site_state() de Google Drive: no necesita credenciales.
Se ejecuta UNA vez al inicio del job, antes de generar modelos.

Uso: python restore_site.py [carpeta_site]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("SITE_URL", "https://meteik.github.io/iuvpy").rstrip("/")
SITE = sys.argv[1] if len(sys.argv) > 1 else "site"
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fetch(url, tries=4):
    """Devuelve los bytes, o None si es 404. Reintenta ante errores de red."""
    ultimo = None
    for i in range(tries):
        try:
            req = urllib.request.Request(
                f"{url}?t={int(time.time())}",
                headers={"User-Agent": "iuvpy-restore", "Cache-Control": "no-cache"},
            )
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            ultimo = e
        except Exception as e:  # red, timeout, etc.
            ultimo = e
        time.sleep(5 * (i + 1))
    raise RuntimeError(f"No se pudo descargar {url}: {ultimo}")


def main():
    os.makedirs(SITE, exist_ok=True)
    raw = fetch(f"{BASE}/status.json")
    if raw is None:
        print("::warning::No hay status.json publicado todavía; se parte de cero.")
        return 0

    status = json.loads(raw.decode("utf-8"))
    with open(os.path.join(SITE, "status.json"), "wb") as f:
        f.write(raw)
    print(f"status.json restaurado ({len(status)} modelos)")

    for clave, datos in status.items():
        img = datos.get("image") if isinstance(datos, dict) else None
        if not isinstance(img, str) or img.startswith("/") or ".." in img:
            continue
        data = fetch(f"{BASE}/{img}")
        if data is None:
            print(f"::warning::El mapa publicado {img} no existe (clave {clave}).")
            continue
        if not data.startswith(PNG_MAGIC):
            raise RuntimeError(f"{img} no es un PNG válido; abortando para no publicar basura.")
        destino = os.path.join(SITE, img)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "wb") as f:
            f.write(data)
        print(f"restaurado {img} ({len(data) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
