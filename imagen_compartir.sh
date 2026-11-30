# Qué imagen sale al compartir el enlace de la tienda (WhatsApp, Instagram), según la fecha (30-nov).
# Mientras la promoción de config.js está anunciada o vigente (de «anunciar» a «hasta»), la de la promoción; fuera de
# esas fechas, la de siempre. Las fechas se leen de config.js para no escribirlas dos veces.
# La usan publicar.sh (la pone en index.html) y reconstruir.sh (si la de index.html ya no toca, vuelve a publicar:
# así el 1 de enero vuelve sola la imagen de siempre aunque nadie cambie nada).
imagen_compartir() {
  local hoy anunciar hasta
  hoy=$(date +%Y-%m-%d)
  anunciar=$(grep -oE "anunciar: '[0-9-]+'" config.js | grep -oE "[0-9]{4}-[0-9]{2}-[0-9]{2}")
  hasta=$(grep -oE "hasta: '[0-9-]+'" config.js | grep -oE "[0-9]{4}-[0-9]{2}-[0-9]{2}")
  if [ -n "$anunciar" ] && [ -n "$hasta" ] && [ -f img/compartir_diciembre.jpg ] \
     && [[ ! "$hoy" < "$anunciar" ]] && [[ ! "$hoy" > "$hasta" ]]; then
    echo compartir_diciembre.jpg
  else
    echo compartir_fragancias.jpg
  fi
}
# El texto bajo la imagen al compartir cambia en las mismas fechas que la imagen (30-nov), así no se contradicen.
texto_compartir() {
  if [ "$(imagen_compartir)" = compartir_diciembre.jpg ]; then
    echo "Promoción de diciembre: 10 % de descuento al llevar 2 perfumes, 15 % al llevar 3 y 20 % al llevar 4 o más. Originales árabes, de diseñador y de nicho; pagas al recibir."
  else
    echo "Perfumes originales árabes, de diseñador y de nicho. Pide por WhatsApp y paga al recibir."
  fi
}
