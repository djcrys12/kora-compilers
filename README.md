# kora-compilers

Compiladores de **KORA** en GitHub Actions: video 1080p, APK Android, EXE Windows e ISO.
KORA despacha trabajos con `repository_dispatch` (`kora-build-video|apk|exe|iso`) o a mano
con `workflow_dispatch`; cada workflow sube el archivo como artefacto y avisa a KORA
con callback firmado HMAC (`scripts/callback.py`).

- `.github/workflows/` — los 4 workflows.
- `scripts/render_video.py` — video 1080p con ffmpeg (escenas, subtítulos, voz espeak-ng, portada).
- `scripts/make_iso.py` — ISO9660 en Python puro (pruebas locales; en Actions se usa xorriso).
- `templates/android/` — app WebView compilable con Gradle; firma por secretos.
- `templates/windows/` — programa Tkinter empaquetado con PyInstaller en runner Windows.
- `GUIA_CHRISTIAN.md` — pasos para conectar GitHub y los secretos.

Secretos del repo: `KORA_CALLBACK_SECRET` y, para APK de tienda, `KORA_KEYSTORE_BASE64`,
`KORA_KEYSTORE_PASSWORD`, `KORA_KEY_ALIAS`, `KORA_KEY_PASSWORD`.
Hecha y diseñada en Puebla por DJ Crys.
