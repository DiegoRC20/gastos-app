#!/usr/bin/env python3
"""Sube un vídeo a Gemini, pide una revisión con imagen y sonido, e imprime el informe."""
import argparse
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://generativelanguage.googleapis.com"
MAX_BYTES = 2 * 1024**3  # límite por archivo de la Files API

REVISION = """Eres un editor de vídeo profesional y exigente. Mira el vídeo entero, con su sonido, y responde en español.

1. Resumen: qué se ve y qué se oye, en dos frases.
2. Fallos, del más grave al más leve. Para cada uno: minuto y segundo, qué pasa, por qué molesta al espectador y cómo arreglarlo. Revisa:
   - gancho de los tres primeros segundos y ritmo
   - animaciones: movimiento lineal o robótico, saltos, entradas o salidas bruscas
   - rótulos: legibilidad, tiempo en pantalla, ortografía, textos cortados o tapados
   - composición, color y coherencia visual entre planos
   - sonido: volumen, cortes, música que tapa la voz, sincronía con la imagen
3. Lo que funciona y conviene no tocar.

Informa solo de lo que veas u oigas de verdad. Si algo está bien, dilo; no inventes fallos."""


def llamar(url, clave, metodo="GET", datos=None, cabeceras=None, espera=120):
    pet = urllib.request.Request(url, data=datos, method=metodo, headers=cabeceras or {})
    pet.add_header("x-goog-api-key", clave)
    try:
        with urllib.request.urlopen(pet, timeout=espera) as r:
            return r.headers, r.read()
    except urllib.error.HTTPError as e:
        cuerpo = e.read().decode("utf-8", "replace")
        try:
            cuerpo = json.loads(cuerpo)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            cuerpo = cuerpo[:500]
        sys.exit(f"Gemini respondió {e.code}: {cuerpo}")
    except OSError as e:
        sys.exit(f"No se pudo conectar con Gemini: {e}")


def subir(ruta, mime, clave):
    tam = os.path.getsize(ruta)
    cab, _ = llamar(
        f"{API}/upload/v1beta/files", clave, "POST",
        json.dumps({"file": {"display_name": "video"}}).encode(),
        {
            "Content-Type": "application/json",
            "X-Goog-Upload-Protocol": "resumable",
            "X-Goog-Upload-Command": "start",
            "X-Goog-Upload-Header-Content-Length": str(tam),
            "X-Goog-Upload-Header-Content-Type": mime,
        },
    )
    with open(ruta, "rb") as f:
        _, cuerpo = llamar(
            cab["X-Goog-Upload-URL"], clave, "POST", f,
            {
                "Content-Type": mime,
                "Content-Length": str(tam),
                "X-Goog-Upload-Offset": "0",
                "X-Goog-Upload-Command": "upload, finalize",
            },
            espera=1800,
        )
    return json.loads(cuerpo)["file"]


def esperar(archivo, clave, limite=600):
    fin = time.monotonic() + limite
    while archivo.get("state") != "ACTIVE":
        if archivo.get("state") == "FAILED":
            sys.exit("Gemini no pudo procesar el vídeo. Prueba a exportarlo en MP4 (H.264 + AAC).")
        if time.monotonic() > fin:
            sys.exit("Gemini tardó demasiado en procesar el vídeo.")
        time.sleep(3)
        archivo = json.loads(llamar(f"{API}/v1beta/{archivo['name']}", clave)[1])
    return archivo


def preguntar(archivo, mime, texto, fps, modelo, clave):
    peticion = {
        "model": modelo,
        "input": [
            {"type": "video", "uri": archivo["uri"], "mime_type": mime,
             "processing": {"type": "static", "fps": fps}},
            {"type": "text", "text": texto},
        ],
    }
    _, cuerpo = llamar(f"{API}/v1beta/interactions", clave, "POST",
                       json.dumps(peticion).encode(),
                       {"Content-Type": "application/json"}, espera=900)
    datos = json.loads(cuerpo)
    partes = [c["text"] for paso in datos.get("steps", []) if paso.get("type") == "model_output"
              for c in paso.get("content", []) if c.get("type") == "text"]
    if not partes:
        sys.exit("Gemini no devolvió texto. Respuesta: " + json.dumps(datos)[:800])
    return "\n".join(partes)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video")
    p.add_argument("--pregunta", help="pregunta concreta en lugar de la revisión general")
    p.add_argument("--fps", type=float, default=4, help="fotogramas por segundo que mira Gemini (0-24)")
    p.add_argument("--modelo", default="gemini-helium")
    a = p.parse_args()

    if not os.path.isfile(a.video):
        sys.exit(f"No existe el archivo: {a.video}")
    if not 0 < a.fps <= 24:
        sys.exit("--fps debe ser mayor que 0 y como máximo 24.")
    if os.path.getsize(a.video) > MAX_BYTES:
        sys.exit("El vídeo pasa de 2 GB, el máximo de Gemini. Comprímelo antes.")
    mime = mimetypes.guess_type(a.video)[0] or ""
    if not mime.startswith("video/"):
        sys.exit(f"No parece un vídeo: {a.video}")
    clave = os.environ.get("GEMINI_API_KEY")
    if not clave:
        sys.exit("Falta GEMINI_API_KEY. Consíguela gratis en https://aistudio.google.com/apikey")

    print("Subiendo el vídeo a Gemini...", file=sys.stderr)
    archivo = subir(a.video, mime, clave)
    try:
        archivo = esperar(archivo, clave)
        print("Gemini está viendo el vídeo...", file=sys.stderr)
        print(preguntar(archivo, mime, a.pregunta or REVISION, a.fps, a.modelo, clave))
    finally:
        llamar(f"{API}/v1beta/{archivo['name']}", clave, "DELETE")


if __name__ == "__main__":
    main()
