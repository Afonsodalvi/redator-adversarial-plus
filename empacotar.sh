#!/usr/bin/env bash
# Gera dist/redator-adversarial-plus.skill (um zip com SKILL.md e as pastas da skill, sem testes nem .git).
set -euo pipefail
cd "$(dirname "$0")"
nome="redator-adversarial-plus"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/$nome/evidence" dist
cp -R SKILL.md LICENSE workflows lib templates scripts "$tmp/$nome/"
cp evidence/manifest.md "$tmp/$nome/evidence/"
find "$tmp" -name "__pycache__" -prune -exec rm -rf {} +
rm -f "dist/$nome.skill"
(cd "$tmp" && zip -qr -X "$OLDPWD/dist/$nome.skill" "$nome")
echo "criado: dist/$nome.skill"
