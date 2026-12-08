#!/usr/bin/env bash
# Publicacion unica del Reel del Decreto 1843 (aprobada por el usuario el 2026-12-06).
# publish omite las redes ya publicadas, asi que es seguro reintentar.
S="$HOME/.hermes/skills/meta-social-publisher/scripts/meta_social.py"
D="blog-formato-control-plagas-narrado-reel-20261207-201016"
echo "Reel $D"
for net in facebook instagram; do
  echo "--- $net ---"
  python3 "$S" publish --draft "$D" --to "$net" 2>&1 | tail -6
done
