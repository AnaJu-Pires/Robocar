"""Mostra a bateria lida pela ESP32, sem mexer nos motores (so le a telemetria; nao manda comando).

Uso (pelo SSH):  make bateria        ou   python3 bateria.py [--esp32 /dev/ttyUSB0] [--segundos 2]
Com o programa do robo rodando (servico ou make carro) a porta esta ocupada: a bateria ja aparece
na tela dele ("bat=...").
"""

import argparse
import sys
import time

from robocar import bateria, configuracao, protocolo
from robocar.esp32 import LinkESP32, abrir_porta


def main():
    ap = argparse.ArgumentParser(description="Bateria lida pela ESP32 (nao move o robo)")
    ap.add_argument("--esp32", default=None, help="porta (padrao: config.json ou /dev/ttyUSB0)")
    ap.add_argument("--segundos", type=float, default=2.0)
    args = ap.parse_args()
    cfg = configuracao.carregar_config()
    porta = args.esp32 or cfg["esp32"]["porta"] or "/dev/ttyUSB0"
    try:
        link = LinkESP32(abrir_porta(porta, cfg["esp32"]["baud"]))
    except Exception as e:  # porta ocupada (programa do robo rodando) ou ESP32 desligada
        print("Nao consegui abrir %s: %s" % (porta, e))
        print("Se o robo estiver rodando (servico/make carro), a bateria aparece na tela dele.")
        return 1
    fim = time.time() + args.segundos
    while time.time() < fim:
        link.ler()
        time.sleep(0.05)
    tel = link.telemetria
    link.ser.close()          # sem $S nem $M: nada e enviado para a ESP32
    if not tel:
        print("A ESP32 nao mandou telemetria em %.0f s (firmware gravado? cabo USB?)." % args.segundos)
        return 1
    print("Bateria: %s | estado da ESP32: %s" % (bateria.texto_bateria(tel),
                                                 protocolo.NOMES_ESTADO.get(tel["estado"], tel["estado"])))
    print("Referencia 3S: 12,6 V cheia | 11,4 V ~50% | 11,1 V ~30% | 9,9 V aviso | 9,6 V corta os motores (e a Jetson desliga em 30 s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
