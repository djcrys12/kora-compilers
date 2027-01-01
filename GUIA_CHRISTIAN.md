# KORA · Conectar los compiladores (GitHub Actions) — guía para Christian

Con esto KORA podrá entregar el **archivo final**: video 1080p, APK firmada, EXE e ISO.
Es gratis en repos públicos de GitHub (y con minutos gratis mensuales en privados).
Nadie crea cuentas por ti: tú conectas tu GitHub con el enlace que te manda Ziggy.

## Pasos (una sola vez)
1. **Conecta GitHub** con el enlace de conexión que te envíe Ziggy e inicia sesión con tu cuenta.
2. **Crea un repositorio** nuevo, por ejemplo `kora-compilers` (puede ser privado).
3. **Sube esta carpeta** (`kora_compilers`) a ese repo, tal cual, con la carpeta `.github`.
   Ziggy puede subirla por ti en cuanto GitHub esté conectado.
4. En el repo: **Settings → Secrets and variables → Actions → New repository secret** y agrega:
   - `KORA_CALLBACK_SECRET` — una clave larga inventada por ti (la misma se pone en el servidor KORA).
   - Para APK firmada con tu firma: `KORA_KEYSTORE_BASE64` (tu keystore en base64),
     `KORA_KEYSTORE_PASSWORD`, `KORA_KEY_ALIAS` y `KORA_KEY_PASSWORD`.
     Sin esto, la APK sale firmada de prueba (sirve para probar, no para tienda).
5. En el servidor KORA (Cloudflare) se configuran estos secretos — Ziggy los pone contigo,
   sin imprimirlos: `GITHUB_TOKEN` (token de GitHub con permiso de Actions en ese repo),
   `GITHUB_REPO` = `tu-usuario/kora-compilers`, `KORA_CALLBACK_SECRET` (el mismo del paso 4).

## Cómo trabaja KORA después
- Pides en la app «hazme un video… / una APK… / un EXE… / una ISO…».
- KORA crea el proyecto y lo **despacha a GitHub Actions** (repository_dispatch).
- GitHub compila/renderiza, guarda el archivo como **artefacto descargable** (30 días)
  y avisa a KORA con firma secreta; KORA te deja el enlace en tus proyectos.
- Si GitHub no está conectado, el proyecto queda **«esperando conectar compilador»**,
  sin fingir el archivo final.

## Probar a mano
En el repo, pestaña **Actions** → elige «KORA · Compilar APK / EXE / ISO / video 1080p»
→ **Run workflow** → escribe título y especificación → el archivo queda en *Artifacts*.
