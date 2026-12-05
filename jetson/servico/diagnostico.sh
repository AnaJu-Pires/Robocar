#!/bin/bash
# Junta num arquivo so o que precisa para diagnosticar um problema no carro.
# Uso (na Jetson):  make diagnostico      -> ~/diagnostico_<data>.tar.gz
# Depois, no PC:    scp blitz@blitz-desktop.local:~/diagnostico_*.tar.gz .
set -u
REPO=$(cd "$(dirname "$0")/../.." && pwd)
NOME=diagnostico_$(date +%Y%m%d_%H%M%S)
TMP=$(mktemp -d)
D="$TMP/$NOME"
mkdir -p "$D"

git -C "$REPO" log --oneline -3 > "$D/versao_codigo.txt" 2>&1
# D-088: quem mais usa CPU (21:13/21:19 a Jetson processou a 34-38 fps em vez de 60)
{ uptime; echo; df -h /; echo; free -h; echo; ps -eo pid,pcpu,pmem,etime,args --sort=-pcpu | head -20 | cut -c1-160; } > "$D/sistema.txt" 2>&1
last -x 2>/dev/null | head -40 > "$D/reinicios.txt"
journalctl -u robocar --no-pager -n 3000 > "$D/servico_robocar.txt" 2>&1
dmesg 2>/dev/null | grep -i -E "voltage|current|OC ALARM|soctherm|throttl|mmc|ext4|i/o error|cp210x|ttyUSB|imx219|error -71" \
  | tail -300 > "$D/kernel.txt"
# boot anterior (precisa do journal persistente: make preparar-jetson): como ele terminou?
{ journalctl --list-boots --no-pager | tail -15; echo; echo "== fim do boot anterior"; \
  journalctl -b -1 -n 60 --no-pager; } > "$D/boot_anterior.txt" 2>&1
{ nvpmodel -q 2>&1 | head -2; echo; systemctl is-enabled gpsd.socket ModemManager.service 2>&1; \
  echo; fuser -v /dev/ttyUSB0 2>&1; } > "$D/jetson.txt"
cp "$REPO"/jetson/config/*.json "$D/" 2>/dev/null   # inclui alinhamento.json (make alinhar)
cp ~/carro.log ~/movimento.log "$D/" 2>/dev/null
ls -t "$REPO"/dados/logs/*.csv 2>/dev/null | head -3 | while read -r f; do cp "$f" "$D/"; done
# saida de tela do make carro / bancada / movimento (as 6 mais recentes)
ls -t "$REPO"/dados/logs/*.txt 2>/dev/null | head -6 | while read -r f; do cp "$f" "$D/"; done
ls -t "$REPO"/dados/capturas/*.png 2>/dev/null | head -4 | while read -r f; do cp "$f" "$D/"; done
# fotos de depuracao (--fotos / make fotos): a pasta mais recente; eventos e as periodicas mais recentes
FOTOS=$(ls -td "$REPO"/dados/capturas/*/ 2>/dev/null | head -1)
if [ -n "$FOTOS" ]; then
  mkdir -p "$D/fotos"
  # eventos (largada, linha sumiu, parou...) primeiro, depois as periodicas mais recentes
  find "$FOTOS" -maxdepth 1 -name '*.jpg' ! -name '*periodica*' | sort | tail -200 | while read -r f; do cp "$f" "$D/fotos/"; done
  find "$FOTOS" -maxdepth 1 -name '*periodica.jpg' | sort | tail -150 | while read -r f; do cp "$f" "$D/fotos/"; done
fi

tar czf "$HOME/$NOME.tar.gz" -C "$TMP" "$NOME"
rm -rf "$TMP"
echo "Pronto: $HOME/$NOME.tar.gz ($(du -h "$HOME/$NOME.tar.gz" | cut -f1))"
echo "No PC:  scp blitz@blitz-desktop.local:~/$NOME.tar.gz ."
