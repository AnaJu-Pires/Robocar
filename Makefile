# Robocar Blitz - atalhos. Rode a partir da raiz do repositorio:  make <alvo>
# Variaveis: PYTHON (python3), PORTA (/dev/ttyUSB0), VIDEO (arquivo de video),
#            OPCOES (repassadas ao programa, ex.: OPCOES="--sem-janela --log")

PYTHON ?= python3
PORTA  ?= /dev/ttyUSB0
VIDEO  ?=
OPCOES ?=
JETSON := cd jetson &&
# saida da tela tambem gravada em dados/logs/<alvo>_<data>.txt (entra no make diagnostico)
TELA = 2>&1 | tee -i ../dados/logs/$@_$$(date +%Y%m%d_%H%M%S).txt
MKLOGS := $(shell mkdir -p dados/logs)

.PHONY: competicao calibrar-agora decisoes alinhar distancias metricas chassi chassi-verificar chassi-cortar chassi-negativos sim-esp32 ajuda testes benchmark calibrar visao fotos gravar video carro bancada movimento bateria servico preparar-jetson diagnostico calibrar-auto config placa drc limpar

ajuda:  ## lista os alvos
	@echo "Alvos (make <alvo>):"
	@grep -E '^[a-z0-9-]+:.*## ' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/' | expand -t 18

testes:  ## testes automaticos (sem camera e sem ESP32)
	$(JETSON) $(PYTHON) -m unittest discover -s testes -t . -v

benchmark:  ## tempo do algoritmo atual x original nesta maquina
	$(JETSON) $(PYTHON) -m testes.benchmark

calibrar:  ## calibracao preto/branco -> jetson/config/calibracao.json
	$(JETSON) $(PYTHON) calibrar.py $(OPCOES)

calibrar-auto:  ## calibracao sem janela: ESPERA O BOTAO DE LARGADA (robo na pista, sem cabo), calibra e salva; nao anda
	$(JETSON) $(PYTHON) -u calibrar.py --auto --esp32 $(PORTA) $(OPCOES) $(TELA)

calibrar-agora:  ## calibracao sem janela na hora, sem esperar o botao (linha e chao visiveis embaixo)
	$(JETSON) $(PYTHON) -u calibrar.py --auto $(OPCOES) $(TELA)

distancias:  ## chassi novo: fita atravessada a distancias medidas do eixo -> distancia cega, faixas, avanco_cm e box_cm (nao move motores)
	$(JETSON) $(PYTHON) -u calibrar_distancias.py $(OPCOES) $(TELA)

alinhar:  ## camera torta: robo centrado e reto sobre uma fita reta -> config/alinhamento.json (nao move motores)
	$(JETSON) $(PYTHON) -u alinhar_camera.py $(OPCOES) $(TELA)

visao:  ## camera ao vivo, so visualizacao (nao move motores)
	$(JETSON) $(PYTHON) seguir_linha.py $(OPCOES)

fotos:  ## pelo SSH: camera ao vivo SEM janela, salva imagem+mascara em dados/capturas/<data>/ (SEG=2; Ctrl+C para)
	$(JETSON) $(PYTHON) seguir_linha.py --sem-janela --fotos $(or $(SEG),2) $(OPCOES)

gravar:  ## camera ao vivo gravando quadros em dados/gravacoes/
	$(JETSON) $(PYTHON) seguir_linha.py --gravar $(OPCOES)

video:  ## reprocessa um video: make video VIDEO=dados/gravacoes/arquivo.avi
	@test -n "$(VIDEO)" || (echo "use: make video VIDEO=dados/gravacoes/arquivo.avi" && false)
	F="$$(realpath '$(VIDEO)')" && $(JETSON) $(PYTHON) seguir_linha.py --fonte "$$F" $(OPCOES)

carro:  ## modo corrida: ESP32 + sem janela + log em dados/logs/ (PORTA=/dev/ttyUSB0)
	$(JETSON) $(PYTHON) -u seguir_linha.py --esp32 $(PORTA) --sem-janela --log $(OPCOES) $(TELA)

# D-094/D-095: tomada 1 (tudo ou nada) na 1a largada; da 2a em diante, o config.json (tomada 2, segura).
# No U do fim da reta longa: ate ~83 cm/s a busca acertou 6 de 6, acima de ~89 errou 6 de 7. Retas da volta de 36,6 s
# (v_reta 0,75), freio ao sair da reta (D-091), curva fechada com a de fora ate 1,0 e a direita dando re; busca forte
TOMADA1 = --tomada1 controle.v_reta=0.75 --tomada1 controle.fora_saida_reta_s=0.5 \
	--tomada1 controle.giro_max=0.75 --tomada1 controle.roda_fora_max=1.0 \
	--tomada1 controle.roda_dentro_min=-0.3 --tomada1 controle.re_so_direita=true \
	--tomada1 controle.v_busca=0.8 --tomada1 controle.busca_v_max=1.0 --tomada1 controle.busca_roda_dentro=-0.5

competicao:  ## 2 tomadas: 1a largada tudo ou nada, 2a (pelo botao) a segura do config.json (PORTA=/dev/ttyUSB0)
	$(JETSON) $(PYTHON) -u seguir_linha.py --esp32 $(PORTA) --sem-janela --log --fotos 0.5 $(TOMADA1) $(OPCOES) $(TELA)

sim-esp32:  ## simula o firmware da ESP32 no PC e testa com o codigo da Jetson (g++)
	bash firmware/simulacao/compilar.sh

bancada:  ## teste de motores com janela e log, armando pela Jetson (RODAS SUSPENSAS!)
	$(JETSON) $(PYTHON) -u seguir_linha.py --esp32 $(PORTA) --log --armar $(OPCOES) $(TELA)

bateria:  ## mostra a bateria lida pela ESP32 (V e % estimada); nao move o robo (PORTA=/dev/ttyUSB0)
	$(JETSON) $(PYTHON) bateria.py --esp32 $(PORTA)

movimento:  ## sem camera: frente, giro 360 e re pela ESP32 (largada no botao; OPCOES="--armar" = rodas no ar)
	$(JETSON) $(PYTHON) -u teste_movimento.py --esp32 $(PORTA) $(OPCOES) $(TELA)

preparar-jetson:  ## uma vez: tira gpsd/ModemManager da porta da ESP32, journal persistente, confere camera e porta
	sudo bash jetson/servico/preparar_jetson.sh

servico:  ## instala o inicio automatico no boot (modo carro; pede a senha do sudo)
	sudo bash jetson/servico/instalar.sh $(PORTA)

decisoes:  ## linha do tempo das decisoes de cada volta (ultimo log ou LOG=dados/logs/x.csv); nao precisa do robo
	$(JETSON) $(PYTHON) linha_do_tempo.py $(if $(LOG),$(abspath $(LOG)),)

metricas:  ## numeros da ultima corrida (ou LOG=dados/logs/x.csv; PULSOS=pulsos por volta da roda)
	$(JETSON) $(PYTHON) metricas_log.py $(LOG) $(if $(PULSOS),--pulsos-volta $(PULSOS),)

diagnostico:  ## junta logs, configuracao e fotos em ~/diagnostico_<data>.tar.gz
	bash jetson/servico/diagnostico.sh

config:  ## mostra os parametros efetivos (padrao + config.json)
	$(JETSON) $(PYTHON) seguir_linha.py --mostrar-config

placa:  ## regenera as saidas da placa da ESP32 (PDFs 1:1, furacao, STEP, imagens) com o kicad-cli
	bash hardware/placa_esp32/gerar_saidas.sh

placa-interface:  ## placa de interface (desligar/LEDs/luz): verifica o desenho furo a furo, grava layout.json e a imagem, roda os negativos
	cd hardware/placa_desligar && $(PYTHON) layout.py && $(PYTHON) layout.py --negativos

placa-distribuicao:  ## placa de distribuicao (fusivel/chave/saidas): gera, roda DRC e verificacoes, grava PDFs 1:1; roda os negativos
	cd hardware/placa_distribuicao && $(PYTHON) placa.py && $(PYTHON) placa.py --negativos

drc:  ## placa da ESP32: DRC + so B.Cu + paridade esquema x placa (precisa do Python do KiCad)
	$(PYTHON) hardware/placa_esp32/verificar.py

chassi:  ## chassi v4 (3 andares): verifica e gera DXF, PDF 1:1, STEP, imagens (T=espessura FOLGA=folga do rasgo)
	cd mecanica/chassi_v4/fonte && $(PYTHON) gerar.py

chassi-verificar:  ## chassi v4 (3 andares): so as verificacoes (massa, CG, tombamento, interferencia, cabos...)
	cd mecanica/chassi_v4/fonte && $(PYTHON) gerar.py --so-verificar

chassi-cortar:  ## chassi v4 (3 andares): como chassi-verificar, mas medida estimada que muda o corte vira ERRO
	cd mecanica/chassi_v4/fonte && $(PYTHON) gerar.py --so-verificar --para-cortar

chassi-negativos:  ## chassi v4 (3 andares): prova que cada verificacao pega um defeito plantado (~2 min)
	cd mecanica/chassi_v4/fonte && $(PYTHON) testes_negativos.py

limpar:  ## remove caches do Python
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
