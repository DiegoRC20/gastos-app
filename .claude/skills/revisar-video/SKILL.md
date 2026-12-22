---
name: revisar-video
description: Mira y escucha un vídeo completo con Gemini y dice qué falla (ritmo, animación, rótulos, sonido, sincronía), con minuto y segundo. Úsala siempre después de renderizar o editar un vídeo, antes de darlo por terminado, y cuando el usuario pida "revisa el vídeo", "mira este vídeo", "qué le falla", "transcribe el vídeo" o pregunte algo sobre el contenido de un archivo de vídeo.
---

# Revisar vídeo con Gemini

Claude no puede ver vídeo ni oír audio. Esta skill se lo pide a Gemini y devuelve un informe en texto.

## Uso

```bash
python3 <carpeta-de-la-skill>/scripts/revisar_video.py VIDEO
python3 <carpeta-de-la-skill>/scripts/revisar_video.py VIDEO --fps 8
python3 <carpeta-de-la-skill>/scripts/revisar_video.py VIDEO --pregunta "¿Se lee bien el rótulo del segundo 4?"
```

- `--fps` (por defecto 4, máximo 24): fotogramas por segundo que mira Gemini. Sube a 8-12 para juzgar animaciones en clips de menos de un minuto; baja a 1 en vídeos de más de cinco minutos.
- `--pregunta`: sustituye la revisión general por una pregunta concreta.
- `--modelo` (por defecto `gemini-helium`): si Google lo retira, consulta https://ai.google.dev/gemini-api/docs/models.

## Flujo

1. Renderiza el vídeo.
2. Ejecuta el script y lee el informe.
3. Comprueba cada fallo antes de tocar nada: extrae el fotograma con `ffmpeg -ss SEGUNDO -i VIDEO -frames:v 1 fotograma.png` y míralo. Gemini se equivoca a veces, sobre todo con tiempos exactos y textos pequeños.
4. Corrige lo confirmado, vuelve a renderizar y revisa otra vez. Para tras dos o tres vueltas y cuenta al usuario lo que quede.

## Clave

Necesita `GEMINI_API_KEY`, gratis en https://aistudio.google.com/apikey. Nunca la escribas en un archivo del proyecto ni pidas al usuario que la pegue en el chat.

## Privacidad

El vídeo se sube a los servidores de Google y el script lo borra al terminar. En el plan gratuito, Google puede usar el contenido para mejorar sus productos. Avisa al usuario antes de subir un vídeo con datos privados o de clientes.
