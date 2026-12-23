#!/usr/bin/env bash
# Build a one-page resume and check it.
# Usage, from anywhere: build_resume.sh companies/acme/resume-backend-pt.tex [keyword ...]
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../../.."

tex=${1:?usage: build_resume.sh FILE.tex [keyword ...]}
shift
pdf=${tex%.tex}.pdf

if ! command -v pdflatex >/dev/null || ! command -v pdftotext >/dev/null; then
  echo "Missing LaTeX tools. On Ubuntu, as root:" >&2
  echo "  apt-get update && apt-get install -y --no-install-recommends texlive-latex-extra texlive-fonts-extra texlive-lang-portuguese cm-super poppler-utils" >&2
  exit 1
fi

if ! log=$(pdflatex -interaction=nonstopmode -halt-on-error -output-directory="$(dirname "$tex")" "$tex"); then
  tail -n 25 <<<"$log" >&2
  exit 1
fi
rm -f "${tex%.tex}".{aux,log,out}

pages=$(pdfinfo "$pdf" | awk '/^Pages:/ {print $2}')
if [[ $pages != 1 ]]; then
  echo "FAIL: $pdf has $pages pages, it must have 1" >&2
  exit 1
fi

text=$(pdftotext -layout "$pdf" - | tr -s '[:space:]' ' ')
for contact in "andregabrielmelo@gmail.com" "linkedin.com/in/andre-de-melo"; do
  if ! grep -qiF -- "$contact" <<<"$text"; then
    echo "FAIL: '$contact' can't be read as text in $pdf" >&2
    exit 1
  fi
done

echo "OK: $pdf, 1 page"
for keyword in "$@"; do
  grep -qiF -- "$keyword" <<<"$text" && echo "  found    $keyword" || echo "  missing  $keyword"
done
