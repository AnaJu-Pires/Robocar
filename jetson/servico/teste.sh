#!/bin/bash
# D-108: testes controlados com o robo sem cabo. Roda em segundo plano, solto do SSH: tirar o cabo nao para o programa.
#   (com o make carro direto no SSH, uns 15 min depois de tirar o cabo a conexao expira e o programa morre)
# Uso: make teste TESTE=u_piloto | make teste-situacao TESTE=u_piloto | make teste-parar
set -u
ACAO="${1:-}"; NOME="${2:-}"; PORTA="${3:-/dev/ttyUSB0}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$AQUI/../.." && pwd)"
TRAVA="${TMPDIR:-/tmp}/robocar_teste.lock"
PIDF="${TMPDIR:-/tmp}/robocar_teste.pid"
PARAR="${TMPDIR:-/tmp}/robocar_teste.parar"     # pedido de parada: vale tambem com o programa abrindo ou reabrindo
TELA="$REPO/dados/experimentos/$NOME/tela.txt"

DEV="${DEV:-/dev}"
RUIDO='^(GST_ARGUS|CONSUMER:|   (Camera (index|mode)|Output Stream|seconds to Run|Frame Rate)|\[ WARN|LEDs do J41|[[:space:]]*$)'

rodando() { ! flock -n "$TRAVA" true; }

# a porta pedida; se ela nao existe e ha uma so ttyUSB, essa (o numero muda quando se mexe no cabo)
achar_porta() {
  if [ -e "$PORTA" ]; then echo "$PORTA"; return; fi
  set -- "$DEV"/ttyUSB*
  if [ $# = 1 ] && [ -e "$1" ]; then echo "$1"; fi
}

case "$ACAO" in
iniciar)
  if [ ! -f "$REPO/jetson/config/experimentos/$NOME.json" ]; then
    echo "Diga qual teste: make teste TESTE=nome. Ha:"; ls "$REPO/jetson/config/experimentos" | sed 's/\.json$//; s/^/  /'; exit 2
  fi
  if rodando; then
    echo ">>> Ja ha um teste rodando; ele continua. Para ver: make teste-situacao TESTE=$NOME. Para parar: make teste-parar"; exit 1
  fi
  if pgrep -f 'seguir_linha\.py' > /dev/null; then
    echo "ERRO: outro programa do robo esta aberto (make carro ou o servico). Feche antes:"; pgrep -af 'seguir_linha\.py'; exit 1
  fi
  mkdir -p "$(dirname "$TELA")"
  echo "=== $(date '+%Y-%m-%d %H:%M:%S') $NOME ===" >> "$TELA"
  setsid nohup bash "$AQUI/teste.sh" _laco "$NOME" "$PORTA" >> "$TELA" 2>&1 < /dev/null &
  echo "Teste $NOME aberto em segundo plano. Espere o PODE TIRAR O CABO (Ctrl+C aqui so fecha esta tela)."
  tail -n 1 -f "$TELA" | grep --line-buffered -vE "$RUIDO"
  ;;
_laco)
  exec 9> "$TRAVA"; flock -n 9 || exit 1
  cd "$REPO/jetson" || exit 1
  rm -f "$PARAR"
  while [ ! -e "$PARAR" ]; do
    P="$(achar_porta)"
    if [ -z "$P" ]; then
      echo ">>> ESPERANDO A ESP32: nao ha $PORTA. Confira o cabo USB entre a ESP32 e a Jetson; abre sozinho quando ela aparecer"
      while [ -z "$P" ] && [ ! -e "$PARAR" ]; do sleep 1; P="$(achar_porta)"; done
      [ -e "$PARAR" ] && break
      echo ">>> ESP32 encontrada em $P"; sleep 1
    fi
    python3 -u seguir_linha.py --esp32 "$P" --sem-janela --experimento "$NOME" &
    echo $! > "$PIDF"
    wait $!; r=$?
    rm -f "$PIDF"
    # 0 = parado de proposito; 2 = erro nos parametros; o resto (camera, cabo da ESP32) tenta de novo
    if [ "$r" = 0 ] || [ "$r" = 2 ] || [ -e "$PARAR" ]; then echo ">>> teste fechado (codigo $r)"; exit "$r"; fi
    echo ">>> o programa caiu (codigo $r); abrindo de novo em 3 s"; sleep 3
  done
  ;;
parar)
  if rodando; then
    touch "$PARAR"
    [ -f "$PIDF" ] && kill -TERM "$(cat "$PIDF")" 2> /dev/null
    for _ in $(seq 20); do rodando || break; sleep 0.5; done
    if rodando; then echo "ERRO: ainda esta rodando"; exit 1; fi
    echo ">>> teste parado; os dados estao salvos"
  else
    echo "Nenhum teste rodando."
  fi
  ;;
situacao)
  if rodando; then echo "Programa: RODANDO"; else echo "Programa: parado"; fi
  cd "$REPO/jetson" && python3 situacao_teste.py "$NOME"
  ;;
*) echo "uso: teste.sh iniciar|parar|situacao NOME [PORTA]"; exit 2 ;;
esac
