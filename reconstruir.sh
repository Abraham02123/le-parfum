#!/usr/bin/env bash
# Reconstrucción automática de la tienda (27-nov). La lanza la tarea programada «LeParfum_Reconstruir» cada 5 minutos
# (reconstruir.vbs, sin ventana). Para qué: cuando el dueño agrega un perfume desde el celular (precios.html), solo cambia
# precios.csv en GitHub; la foto, las notas, la descripción y la página de ese perfume las arma ESTA computadora.
#
# Qué hace, en orden:
#   1. Si ya hay otra reconstrucción corriendo, sale (candado reconstruir.lock/; se libera solo a los 30 minutos).
#   2. Si esta carpeta tiene cambios sin publicar (alguien está trabajando en ella), sale SIN tocar nada.
#   3. Mira si en GitHub hay algo nuevo (un guardado desde el celular). Si no hay nada nuevo, sale: cuesta 1 segundo.
#   4. Si hay algo nuevo, corre publicar.sh, que trae los cambios, rearma el catálogo (baja fotos), regenera las
#      páginas, pasa las pruebas y publica. Si falla, deja reconstruir.pendiente y lo reintenta en la siguiente vuelta.
# Registro: datos/reconstruir.log (una línea por vuelta con algo que contar).
set -uo pipefail
cd "$(dirname "$0")"
LOG=datos/reconstruir.log
anotar() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }
# Que el registro no crezca sin fin: si pasa de 500 KB se queda con las últimas 2.000 líneas.
[ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -gt 500000 ] && { tail -n 2000 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; }

# 1-dic: las búsquedas por internet pedidas desde el celular (buscar_internet.sh). Van aparte y en segundo plano, con
# su propio candado, para que una búsqueda (~30 s) no frene la tienda ni la tienda frene la búsqueda. Si existe la
# tarea LeParfum_Buscar (cada minuto) esto sobra pero no estorba: el candado buscar.lock impide que corran dos.
[ -f buscar_internet.sh ] && { nohup bash buscar_internet.sh >/dev/null 2>&1 & }

if ! mkdir reconstruir.lock 2>/dev/null; then
  if [ -n "$(find reconstruir.lock -maxdepth 0 -mmin +30 2>/dev/null)" ]; then
    anotar "candado de más de 30 minutos: se libera (la vuelta anterior murió)"; rmdir reconstruir.lock; mkdir reconstruir.lock || exit 0
  else
    exit 0
  fi
fi
trap 'rmdir reconstruir.lock 2>/dev/null' EXIT
export TIENDA_CANDADO_TOMADO=1   # publicar.sh no vuelve a pedirlo (30-nov)

# 1-dic: foto para los perfumes de los pedidos que se escribieron a mano (pedidos.html). Trabaja sobre el repositorio
# PRIVADO de pedidos y no toca esta carpeta, por eso va antes de la comprobación de «cambios sin publicar». Sin nada
# pendiente es una consulta de ~1 s; un fallo aquí no frena la reconstrucción de la tienda.
for c in python py /d/trading-ai-system/venv/Scripts/python.exe; do
  if command -v "$c" >/dev/null 2>&1; then
    FOTOS=$("$c" -I datos/fotos_pedidos.py 2>&1 | tail -n 12); [ -n "$FOTOS" ] && anotar "$FOTOS"
    # 1-dic: todo perfume pedido que no esté en precios.csv se agrega solo, archivado (pedidos_a_base.py). Escribe en
    # GitHub, no en esta carpeta: el cambio baja en el «fetch» de abajo y se publica en esta misma vuelta o la siguiente.
    LISTA=$("$c" -I datos/pedidos_a_base.py 2>&1 | tail -n 12); [ -n "$LISTA" ] && anotar "$LISTA"; break
  fi
done

if [ -n "$(git status --porcelain)" ]; then
  # Sin anotar cada 5 minutos lo mismo: solo si cambió el motivo.
  grep -q "cambios sin publicar" <(tail -n 1 "$LOG" 2>/dev/null) || anotar "la carpeta tiene cambios sin publicar: no se toca hasta que se publiquen"
  exit 0
fi

RAMA=$(git branch --show-current)
if ! git fetch -q origin "$RAMA" 2>>"$LOG"; then anotar "sin conexión con GitHub: se reintenta en 5 minutos"; exit 0; fi
# 30-nov: si la imagen para compartir que tiene la página ya no es la que toca hoy (empezó o terminó la promoción),
# se publica aunque no haya nada nuevo, para que el cambio no dependa de que el dueño guarde algo.
. ./imagen_compartir.sh
grep -q "img/$(imagen_compartir)\"" index.html || { anotar "la imagen para compartir cambia a $(imagen_compartir) por la fecha"; touch reconstruir.pendiente; }
if [ "$(git rev-parse HEAD)" = "$(git rev-parse "origin/$RAMA")" ] && [ ! -f reconstruir.pendiente ]; then
  exit 0   # nada nuevo desde el celular
fi

anotar "hay cambios nuevos ($(git log --format=%s -1 "origin/$RAMA")): se reconstruye y se publica"
if bash publicar.sh >> "$LOG" 2>&1; then
  rm -f reconstruir.pendiente; anotar "✅ listo: $(git log --format='%h %s' -1)"
else
  touch reconstruir.pendiente; anotar "🔴 publicar.sh falló (detalle arriba); se reintenta en la siguiente vuelta"
fi
