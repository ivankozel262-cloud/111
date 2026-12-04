#!/bin/sh
# Пересобирает рисунки конспекта: tools/fiz/fig.tex -> tools/fiz/fig/NN.svg. Запуск из корня репозитория.
set -e
cd "$(dirname "$0")"
T=$(mktemp -d)
xelatex -interaction=nonstopmode -output-directory="$T" fig.tex > /dev/null || { tail -30 "$T/fig.log"; exit 1; }
N=$(pdfinfo "$T/fig.pdf" | awk '/^Pages:/ {print $2}')
i=1
while [ "$i" -le "$N" ]; do
  pdftocairo -svg -f "$i" -l "$i" "$T/fig.pdf" "fig/$(printf '%02d' "$i").svg"
  i=$((i + 1))
done
rm -rf "$T"
echo "рисунков: $N"
