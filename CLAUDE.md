# linux-checkup: notas para trabajar en el repo

Chequeo de seguridad (y pronto de salud del hardware) para Linux de escritorio, pensado para gente que recién llega desde Windows. Repo público: https://github.com/Gonzz19/linux-checkup. La versión 0.1.0 se publicó el 2026-12-05 y **todavía no se anunció**: la idea es anunciarlo (r/linux, r/archlinux, r/Ubuntu) cuando estén los chequeos de hardware.

El hueco que llena: Lynis y similares son para sysadmins (cientos de hallazgos, ningún arreglo); las herramientas de diagnóstico (`inxi`, `sosreport`, `whatbroke`) muestran datos pero no revisan los problemas típicos de notebooks ni los arreglan. El nombre "linux-doctor" ya lo usa otro repo.

## Reglas de diseño (no negociables)

1. **Un solo archivo** (`linux-checkup`), Python 3.8+ con **solo la biblioteca estándar**. La gente tiene que poder leerlo antes de correrlo; el README recomienda `curl` + `less`, nunca `curl | bash`.
2. **Solo mira por defecto.** Los cambios van únicamente con `--fix`, que muestra los comandos exactos y pregunta antes de cada uno.
3. **Todo lo que se pueda deshacer se guarda** en `~/.local/state/linux-checkup/undo.json` para `--undo`. Si un arreglo no se puede deshacer (p. ej. actualizar), se dice antes de preguntar.
4. **Nunca ofrecer un arreglo que pueda dejar al usuario afuera.** Ej.: no se ofrece apagar SSH si `SSH_CONNECTION` está definido, y al prender ufw se agrega `ufw allow ssh` si hay un servidor SSH activo.
5. **Cada hallazgo explica el porqué en una o dos líneas, en lenguaje normal**, sin jerga. Pensar en alguien que nunca abrió una terminal.
6. Se corre como usuario normal; `sudo` se antepone solo a los comandos de arreglos con `root=True`.
7. Textos para el usuario siempre en los dos idiomas con `T("english", "español")`. El español es rioplatense ("fijate", "corré").

## Cómo está armado

`linux-checkup` está dividido en secciones con comentarios `# ---- nombre`:

- `Result` (id, title, status, summary, why, advice, fix) y `Fix` (summary, commands, undo, root). Estados: `ok`, `warn`, `fail`, `info`, `skip`. Solo `warn`/`fail` cuentan como problemas y solo a esos se les ofrece `--fix`.
- `Context` se arma una vez (`build_context`): familia de distro (`arch`/`debian`/`other`), si es notebook, firewall activo, unidades SSH activas.
- Cada chequeo es `check_xxx(ctx) -> Result | None` (None = no aplica y no se muestra, como Docker sin Docker) y se registra en la lista `CHECKS`.
- `run()` nunca tira excepciones (devuelve 127 si falta el programa, 124 si se pasa de tiempo) y fuerza `LC_ALL=C` para parsear salidas.
- **El parseo va en funciones puras** (`parse_ss`, `parse_sshd_config`, `parse_pacman_last_upgrade`, etc.) separadas de las que ejecutan comandos, para poder testearlas con texto de ejemplo.

### Para agregar un chequeo

1. Funciones puras de parseo + `check_xxx(ctx)`, y agregarlo a `CHECKS`.
2. Tests de los parsers en `tests/test_parsers.py` con salidas reales de Arch y de Ubuntu.
3. Fila en las tablas de `README.md` y `README.es.md`.
4. Probarlo en la compu y en contenedores (ver abajo).

## Probar

```bash
python3 -m unittest discover -s tests -v      # tests de los parsers
./linux-checkup --offline                     # informe en la compu (--offline saltea checkupdates)
./linux-checkup --json | python3 -m json.tool
```

En otras distros, con Docker (en el contenedor no hay systemd, así que lo que dependa de `systemctl` se ve como apagado):

```bash
docker run --rm -v "$PWD":/app:ro ubuntu:24.04 bash -c \
  'apt-get update -qq && apt-get install -y -qq python3 iproute2 >/dev/null; cd /app && python3 -B linux-checkup'
```

Para probar `--fix`/`--undo` del firewall hace falta `--cap-add NET_ADMIN` (solo afecta la red del contenedor). Responder las preguntas con `printf "s\nn\n" | ...`.

La integración continua (`.github/workflows/test.yml`) corre los tests y una prueba de humo en Ubuntu 22.04, 24.04, Debian 12 y Arch con cada push.

## Trampas que ya aparecieron

- **ufw en Ubuntu:** `ufw.service` figura `active` aunque ufw esté apagado. La verdad está en `ENABLED=yes` de `/etc/ufw/ufw.conf` (legible sin root); se exigen las dos cosas.
- **Docker se saltea ufw** con los puertos publicados (`-p 8080:80`). Solo se llama `docker ps` si `docker.service` está activo: con solo `docker.socket`, el comando arrancaría el daemon.
- **sshd:** gana el **primer** valor; los `Include` se procesan en el lugar (Ubuntu incluye `sshd_config.d/*.conf` arriba de todo) y un `Match` corta la sección global. Las contraseñas también entran por `KbdInteractiveAuthentication` (por defecto `yes`) si `UsePAM yes`. En Ubuntu 24.04 SSH arranca por `ssh.socket`.
- **`findmnt` con dos argumentos** los toma como origen y destino: llamarlo de a un punto de montaje. En btrfs el origen viene como `/dev/x[/@]`.
- **`checkupdates`** devuelve 2 cuando no hay nada pendiente y necesita internet. `apt list --upgradable` usa la caché local, que puede estar vieja.
- Los `/var/log/apt/history.log` viejos están rotados en `.gz`.

## Próximo: chequeos de salud del hardware

Salen de soluciones probadas en un setup de Arch del autor:

- **Micrófono que graba silencio.** En algunas notebooks (visto en ASUS ROG Zephyrus G14, Realtek ALC285) el control ALSA `Capture` arranca apagado: el micrófono graba ceros aunque PipeWire lo muestre prendido y al 100%. Detectar: por cada placa de `/proc/asound/cards`, `amixer -c N sget Capture` contiene `[off]`. Arreglo: `amixer -c N sset Capture cap 80%` y `sudo alsactl store` para que persista. Deshacer: `sset Capture nocap`. (El camino del DMIC de AMD ACP6x no sirve en ese modelo: el micrófono es el del códec HDA.) Requiere `amixer` (alsa-utils); si falta, `skip`.
- **Límite de carga de la batería.** Si existe `/sys/class/power_supply/BAT*/charge_control_end_threshold` (ASUS, ThinkPad, Dell, Framework…) y está en 100, sugerir 80% para alargar la vida útil. Escribirlo requiere root y **no persiste**: hace falta reaplicarlo al arrancar y al volver de suspensión (unidad systemd + hook en `/usr/lib/systemd/system-sleep/`). Probablemente `info`, no `warn`.
- **NVIDIA que nunca se apaga** en gráficos híbridos: GPU con vendor `0x10de` y clase `0x03*` en `/sys/bus/pci/devices/*`, con `power/control` en `on` → gasta batería siempre. Arreglo: regla udev `ATTR{power/control}="auto"` para esa placa. Ojo: si la salida HDMI está cableada a la NVIDIA, es normal que quede prendida con un monitor externo; decirlo en el texto.
- **WiFi en canal DFS** (5 GHz, 5250–5730 MHz, canales 52–144): el router puede cortar varios segundos si detecta un radar. Solo consejo (se cambia en el router; recomendar 36–48).

Después: Fedora (`dnf`, firewalld), `sudo` sin contraseña, Secure Boot, actualizaciones automáticas en Arch, paquetes para el AUR y `.deb`.

## Commits

En español, describiendo el cambio para quien usa la herramienta: qué revisa o arregla ahora y por qué.
