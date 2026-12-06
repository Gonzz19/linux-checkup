# linux-checkup

Un chequeo de seguridad amigable para Linux de escritorio, pensado para quienes recién llegan a Linux.

Revisa tu compu, te dice en palabras simples qué está mal y por qué importa, y lo arregla si le decís que sí. Todo cambio se puede deshacer.

[Read in English](README.md)

## Por qué

Las herramientas de seguridad para Linux, como [Lynis](https://github.com/CISOfy/lynis), están hechas para administradores de sistemas: cientos de resultados técnicos y ningún arreglo. Quien viene de Windows necesita otra cosa: una lista corta, en palabras simples, de lo que de verdad importa en una compu personal.

## Cómo usarlo

Es un solo archivo de Python, sin dependencias. Leelo antes de correrlo:

```bash
curl -fsSLO https://raw.githubusercontent.com/Gonzz19/linux-checkup/main/linux-checkup
less linux-checkup
python3 linux-checkup
```

Corrélo con tu usuario normal. Pide `sudo` solo cuando arregla algo.

| Comando | Qué hace |
|---|---|
| `linux-checkup` | Revisa e informa. No cambia nada. |
| `linux-checkup --fix` | Para cada problema: muestra los comandos exactos, pregunta y los ejecuta. |
| `linux-checkup --undo` | Revierte lo que cambió `--fix`, de a un paso. |
| `linux-checkup --json` | Salida para otros programas. |
| `linux-checkup --offline` | Saltea los chequeos que necesitan internet. |
| `linux-checkup --lang en` | Salida en inglés (por defecto usa el idioma del sistema). |

## Qué revisa

| Chequeo | Qué busca | Arreglo |
|---|---|---|
| Firewall | ufw, firewalld o nftables activos | Prende ufw: bloquea lo entrante, deja salir todo |
| Puertos abiertos | Programas esperando conexiones desde la red | Consejo |
| Docker | Contenedores que publican puertos a toda la red, saltándose ufw | Consejo |
| Servidor SSH | SSH corriendo con contraseñas o con acceso de root | Lo apaga (no se ofrece si estás conectado por SSH) |
| Actualizaciones | Días desde la última actualización completa, pendientes y de seguridad | Actualiza el sistema |
| Cifrado del disco | Si `/` y `/home` están sobre LUKS | Consejo (requiere reinstalar) |
| Bloqueo de pantalla | Bloqueo automático en GNOME, Cinnamon, KDE, Hyprland y Sway | Lo activa (GNOME, Cinnamon, KDE) |

Soporta: Arch y derivadas (EndeavourOS, Manjaro), Ubuntu y derivadas (Linux Mint, Pop!_OS), Debian.

## Reglas que sigue

1. Cada resultado explica por qué importa, en una o dos líneas.
2. Nunca cambia nada sin preguntar, y antes muestra los comandos exactos.
3. Todo cambio que se puede deshacer queda guardado para `--undo`.
4. Un solo archivo legible, solo con la biblioteca estándar.

## Próximos pasos

- Salud del hardware: micrófono que graba silencio, límite de carga de la batería, NVIDIA que nunca se apaga, WiFi en canales DFS
- Soporte para Fedora
- Más chequeos: Secure Boot, `sudo` sin contraseña, actualizaciones automáticas en Arch
- Paquetes para el AUR y `.deb`

## Contribuir

Las ideas y los errores son bienvenidos en los issues, sobre todo "este problema me hizo perder horas, debería ser un chequeo". Los tests se corren con:

```bash
python3 -m unittest discover -s tests
```

## Licencia

MIT
