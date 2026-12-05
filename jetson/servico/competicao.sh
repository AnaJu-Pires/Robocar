#!/bin/bash
# D-096: as 2 tomadas da prova so pelo botao, sem mexer no codigo na hora.
#   Tomada 1 (tudo ou nada): este codigo, volta de 35,0 s + trecho lento antes do U (zona_lenta_*) + curvas mais
#   rapidas onde a linha tem folga (zonas_rapidas, D-097); o programa sai
#   quando a 1a largada acaba (parou no box, perdeu a linha ou o botao parou o robo).
#   Tomada 2 (segura): o codigo EXATO da volta de 37,7 s de 05/12 (88ccb3e + v_reta 0,75 + roda_fora_max 0,7), numa
#   copia separada (git worktree em ~/Robocar-segura), com a mesma calibracao e a mesma pasta dados/.
# Uso: make competicao PORTA=/dev/ttyUSB0   (Ctrl+C para tudo)
set -u
PORTA="${1:-/dev/ttyUSB0}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
SEGURA="${SEGURA:-$HOME/Robocar-segura}"
COMMIT_SEGURA=88ccb3e
trap 'echo; echo ">>> make competicao interrompido"; exit 130' INT

# --- copia do codigo da tomada 2 (cria uma vez; confere sempre) ---
if [ ! -d "$SEGURA/jetson" ]; then
  git -C "$REPO" worktree add --detach "$SEGURA" "$COMMIT_SEGURA" || { echo "ERRO: nao criei $SEGURA"; exit 1; }
fi
if [ "$(git -C "$SEGURA" rev-parse --short=7 HEAD)" != "$COMMIT_SEGURA" ]; then
  echo "ERRO: $SEGURA nao esta no commit $COMMIT_SEGURA (git -C $SEGURA checkout --detach $COMMIT_SEGURA)"; exit 1
fi
if ! git -C "$SEGURA" diff --quiet HEAD -- jetson; then
  echo "ERRO: o codigo em $SEGURA/jetson foi alterado (git -C $SEGURA status)"; exit 1
fi
for f in calibracao.json alinhamento.json; do      # locais (fora do git): a mesma calibracao nas duas tomadas
  if [ -f "$REPO/jetson/config/$f" ]; then cp "$REPO/jetson/config/$f" "$SEGURA/jetson/config/$f"; fi
done
if [ ! -L "$SEGURA/dados" ]; then                   # logs e fotos das duas tomadas na mesma pasta (make diagnostico)
  rm -rf "$SEGURA/dados" && ln -s "$REPO/dados" "$SEGURA/dados"
fi

echo "=================================================================="
echo ">>> TOMADA 1 (tudo ou nada): aperte o botao para largar"
echo "=================================================================="
cd "$REPO/jetson" && python3 -u seguir_linha.py --esp32 "$PORTA" --sem-janela --log --fotos 0.5 --uma-largada \
  --ajuste controle.v_reta=0.9 --ajuste controle.roda_fora_max=0.8 \
  --ajuste controle.zona_lenta_v=0.4 --ajuste controle.zona_lenta_de=780 --ajuste controle.zona_lenta_ate=1060 \
  --ajuste "controle.zonas_rapidas=[[0,280,0.32,0.85],[420,680,0.32,0.85],[1600,2100,0.35,0.95]]"
echo
echo "=================================================================="
echo ">>> TOMADA 2 (segura, codigo $COMMIT_SEGURA da volta de 37,7 s): coloque o robo na largada e aperte o botao"
echo "=================================================================="
sleep 2                                             # a camera e a serial da tomada 1 terminam de fechar
cd "$SEGURA/jetson" && exec python3 -u seguir_linha.py --esp32 "$PORTA" --sem-janela --log --fotos 0.5 \
  --ajuste controle.v_reta=0.75 --ajuste controle.roda_fora_max=0.7
