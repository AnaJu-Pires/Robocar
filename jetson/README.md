# jetson/

Software da Jetson Nano: visão, controle e comunicação com a ESP32. A arquitetura e os algoritmos estão em [docs/04_software.md](../docs/04_software.md).

## Instalação na Jetson Nano 4 GB (JetPack 4.6.x)

```bash
sudo apt install python3-numpy python3-serial
sudo usermod -aG dialout $USER                  # acesso à serial da ESP32 (sair e entrar de novo)
python3 -c "import cv2; print(cv2.getBuildInformation())" | grep -i gstreamer   # deve mostrar YES
sudo nvpmodel -m 0 && sudo jetson_clocks        # modo 10 W: exige 5 V / >= 4 A no J25 com J48 fechado
```
Se a fonte de bancada não fornecer 4 A, use `sudo nvpmodel -m 1` (5 W).
**Depois, uma vez:** `make preparar-jetson`. Tira o gpsd e o ModemManager da porta da ESP32 (eles abriam a
`/dev/ttyUSB0` a cada conexão e embaralhavam a telemetria), deixa o journal persistente (o histórico sobrevive ao
desligar) e confere câmera e porta. Desfazer: `sudo bash jetson/servico/preparar_jetson.sh --desfazer`.
**Modo de energia:** o cartão estava em 5 W (`nvpmodel -m 1`) e os logs de 22/11 mostram 60 fps com 3,7 ms por
quadro: **fique em 5 W** (menos calor e menos corrente no XL4016 #1).
**Não instale `opencv-python` por pip na Jetson:** ele vem sem GStreamer e a câmera CSI não abre.

## Uso

Os comandos rodam na raiz do repositório (ver `make ajuda`):

| Comando | O que faz |
|---|---|
| `make testes` | testes automáticos |
| `make calibrar` | calibração preto/branco → `config/calibracao.json` (com janela) |
| `make calibrar-auto` | espera o **botão de largada** (robô na pista, sem cabo), não anda, calibra e salva em `config/calibracao.json`; `make calibrar-agora` calibra na hora |
| `make diagnostico` | junta logs, configuração e fotos em `~/diagnostico_<data>.tar.gz` para análise |
| `make visao` | câmera ao vivo com janelas (não move motores) |
| `make fotos` | **pelo SSH**: câmera ao vivo sem janela; salva imagem + máscara a cada `SEG` s (padrão 2) e nos eventos em `dados/capturas/<data>/` (Ctrl+C para). `make carro OPCOES="--fotos 1"` faz o mesmo andando |
| `make gravar` | idem, gravando vídeo em `dados/gravacoes/` |
| `make guiado` | reconhecimento guiado (empurrando com a mão): cada aperto da largada começa ou termina uma gravação (vídeo em `dados/gravacoes/` + log em `dados/logs/`); os motores **nunca** andam (a ESP32 é desarmada na hora) |
| `make video VIDEO=dados/gravacoes/x.avi` | reprocessa um vídeo |
| `make bancada PORTA=/dev/ttyUSB0` | com a ESP32, arma pela Jetson: **rodas suspensas** |
| `make movimento PORTA=/dev/ttyUSB0` | sem câmera: frente, giro de 360° e ré; largada pelo botão da ESP32 (`OPCOES="--giro 2.2"` ajusta o giro; `--armar` só com as rodas suspensas; `--lados`: só a roda esquerda, só a direita e giro para a direita, para conferir os lados) |
| `make distancias` | chassi novo: fita atravessada a distâncias medidas do eixo → distância cega, alcance das faixas, `avanco_cm` e `box_cm` sugeridos (não mexe nos motores) |
| `make alinhar` | câmera torta: robô centrado e reto sobre uma fita reta → `config/alinhamento.json`; o erro passa a ser medido a partir dali (não mexe nos motores; `OPCOES="--desfazer"` apaga) |
| `make decisoes` | linha do tempo das decisões de cada volta (último log ou `LOG=dados/logs/x.csv`): cada mudança de estado, o que a câmera via e por quê; avisa quando perto e longe discordam; no fim de cada volta, um `--- RESUMO` (tempo, distância, velocidade média, perdas de linha, fração do tempo em reta confirmada) |
| `make carro PORTA=/dev/ttyUSB0` | modo corrida: sem janela, com log; a largada é o botão. `OPCOES="--ajuste controle.v_max=0.5"` muda um parâmetro só nesta execução (repetível) |
| `make config` | parâmetros efetivos |

Diretamente: `cd jetson && python3 seguir_linha.py --help`.
Teclas da janela: `q` sair, `i` iniciar, `p` parar, `f` salvar o quadro.

## Início automático no boot (dia da prova)

Na prova não há SSH: a Jetson liga, o programa abre sozinho no modo corrida e espera o **botão de largada**.

```bash
make servico PORTA=/dev/ttyUSB0      # instala e ativa (uma vez); vale a partir do próximo boot
sudo systemctl start robocar         # iniciar agora, sem reiniciar
journalctl -u robocar -f             # ver as mensagens (LARGADA, PARADO, erros)
sudo systemctl stop robocar          # parar: libera a câmera e a porta para make visao/calibrar/bancada
sudo systemctl disable --now robocar # desligar o início automático
```

* **Botão de largada:** apertar e soltar = largada; apertar com o robô andando = para na hora; **segurar 3 s com o robô parado = desliga a Jetson com segurança**. O LED da ESP32 pisca muito rápido enquanto ela desliga; **com 2 piscadas por segundo (ou apagado), pode desligar a chave**. O LED verde da Jetson não apaga (fica no 5 V): não espere por ele. Precisa da regra do sudo do `make preparar-jetson` (o programa avisa se faltar). Só funciona com o programa do robô rodando (o serviço); pelo SSH, use `sudo shutdown -h now` ([D-039](../docs/decisoes.md)).
* O robô **não anda ao ligar**: só depois do botão. Se a ESP32 não estiver conectada, o serviço tenta de novo a cada ~3 s.
* Enquanto o serviço roda, **nenhum outro programa** abre a câmera ou a ESP32 (`make visao`, `calibrar`, `bancada`, `movimento`): pare o serviço antes.
* Logs CSV de cada corrida em `dados/logs/`, como no `make carro`.
* Arquivos: `jetson/servico/` (`robocar.service`, `iniciar.sh`, `instalar.sh`).

## Desenvolvimento no PC

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r jetson/requirements.txt
make testes
make video VIDEO=dados/gravacoes/arquivo.avi     # vídeos gravados na Jetson
```

## Onde mexer

| Quero… | Arquivo |
|---|---|
| ajustar um parâmetro | `config/config.json` (lista completa: `robocar/configuracao.py`) |
| mudar a detecção da linha | `robocar/visao.py` + `testes/test_visao.py` |
| mudar a lei de controle | `robocar/controle.py` + `testes/test_controle.py` |
| mudar mensagens com a ESP32 | `robocar/protocolo.py` + firmware + `docs/05_protocolo_serial.md` (mesmo commit) |
