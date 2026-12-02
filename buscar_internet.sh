#!/usr/bin/env bash
# Búsqueda de perfumes por internet (1-dic). La lanza la tarea programada «LeParfum_Buscar» cada minuto
# (buscar_internet.vbs, sin ventana). Para qué: desde el celular (pedidos.html y precios.html, botón «Buscar en
# internet») se deja escrito en el repositorio PRIVADO de pedidos lo que hay que buscar (busquedas.json); el celular no
# puede leer Liverpool, Amazon ni Fragrantica por sí mismo (los navegadores lo bloquean), esta computadora sí.
#
# Qué hace: si ya hay otra búsqueda corriendo, sale (candado buscar.lock/; se libera solo a los 10 minutos). Si no,
# corre datos/buscar_internet.py, que mira busquedas.json cada 8 s durante ~4,5 min (1-dic: antes una sola
# vez por vuelta, y el celular esperaba hasta 5 min), contesta cada búsqueda (~5-10 s, tiendas a la vez) y escribe el
# resultado en el mismo archivo para que el celular lo muestre.
# No toca la carpeta de la tienda ni su candado (reconstruir.lock): trabaja solo sobre el repositorio privado.
# Registro: datos/buscar_internet.log (una línea por búsqueda contestada o por fallo).
set -uo pipefail
cd "$(dirname "$0")"
LOG=datos/buscar_internet.log
anotar() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }
[ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 300000 ] && { tail -n 1000 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; }

if ! mkdir buscar.lock 2>/dev/null; then
  if [ -n "$(find buscar.lock -maxdepth 0 -mmin +10 2>/dev/null)" ]; then
    anotar "candado de más de 10 minutos: se libera (la vuelta anterior murió)"; rmdir buscar.lock; mkdir buscar.lock || exit 0
  else
    exit 0
  fi
fi
trap 'rmdir buscar.lock 2>/dev/null' EXIT

for c in python py /d/trading-ai-system/venv/Scripts/python.exe; do
  if command -v "$c" >/dev/null 2>&1; then
    SALIDA=$("$c" -I datos/buscar_internet.py 2>&1 | tail -n 8); [ -n "$SALIDA" ] && anotar "$SALIDA"; break
  fi
done
