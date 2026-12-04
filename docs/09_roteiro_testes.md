# 09 — Roteiro de testes no hardware (tudo pelo SSH)

Do mais simples ao robô na pista. **Não pule etapa**: cada uma depende da anterior. Tudo roda pelo SSH, sem
monitor na Jetson. Os critérios e o registro continuam em [06_testes.md](06_testes.md).

Em cada etapa: rode os comandos, confira o **critério**, e me mande o que está em **"Mandar"**.

## Como trabalhar pelo SSH

* **Pela rede (recomendado):** cabo de rede da Jetson no roteador, o mesmo do PC. A Jetson ganha internet (para o
  `git`) e o PC a acha pelo nome. No **PowerShell do Windows**:
  ```bash
  ssh blitz@blitz-desktop.local
  ```
  Se o nome não responder, pegue o IP da Jetson na lista de aparelhos do roteador (ex.: http://192.168.15.1) e use
  `ssh blitz@IP`. Nos comandos abaixo, troque `blitz-desktop.local` pelo IP se for o caso.
  Depois de ligar ou reiniciar, espere **2–3 min**: o `ping` pode responder antes de o SSH estar pronto
  ("Connection refused"). O endereço IPv6 muda a cada boot: use sempre o nome `.local`.
* **Pelo cabo micro-USB** (`ssh blitz@192.168.55.1`): **não use no PC com Windows 11 da equipe.** Em 27/11 o
  Windows reconheceu a Jetson como "UsbNcm Host Device", não recebeu endereço, e desativar o adaptador ou tirar o cabo
  **travou e reiniciou o PC** várias vezes (falha do driver do Windows, não da Jetson).
* Trazer arquivos da Jetson para o PC (rode **no PC**, não dentro do SSH). Exemplo para uma pasta de fotos:
  ```bash
  scp -r blitz@blitz-desktop.local:Robocar/dados/capturas/PASTA .
  ```
  O `make diagnostico` junta logs, configuração e fotos num arquivo só e mostra o `scp` para trazê-lo. A saída de
  tela do `make carro`, `bancada` e `movimento` também fica gravada em `dados/logs/<alvo>_<data>.txt` e entra nele.
* **Não** use `ssh -X` nem os comandos com janela (`make visao`, `make calibrar`, `make bancada`): pelo SSH use
  `make fotos`, `make calibrar-auto` e `make carro`. O `ssh -X` derrubava a câmera.
* Antes de qualquer teste com a câmera ou a ESP32: `sudo systemctl stop robocar` (se o serviço estiver instalado).
* **Bateria:** `make bateria` mostra a tensão e a % (não mexe nos motores). Com o `make carro`/serviço, ela aparece na
  tela (`bat=...`); abaixo de 9,6 V os motores param e a Jetson desliga sozinha em 30 s ([D-041](decisoes.md)).
  Nos testes de câmera (sem a ESP32 no programa), confira de vez em quando ou use a fonte de bancada.
* Mude **um parâmetro por vez** no `jetson/config/config.json` (`nano jetson/config/config.json`).

## Com monitor na Jetson (etapas 1 a 3 sem precisar de outra pessoa)

Para câmera, calibração e detecção dá para trabalhar **direto na Jetson**, ao lado do robô: monitor HDMI, teclado e
mouse, abrir o Terminal (**Ctrl+Alt+T**) e rodar os comandos com janela. Nenhum deles abre a porta da ESP32: o robô
**não anda**.

1. `cd ~/Robocar && git pull`
2. **Câmera e distância cega:** `make visao`. A janela mostra a imagem ao vivo com a região analisada (linha
   azul-clara). Ponha a tira de fita atravessada à frente do robô e vá puxando até ela sumir pela borda de baixo;
   meça da tira até o eixo das rodas. `q` fecha.
3. **Calibração com escolha da exposição:** robô sobre a linha (linha e chão dentro do retângulo verde), depois
   `make calibrar`:
   * olhe "**Ao vivo: ... contraste**" no rodapé (verde = bom, ≥ 60; vermelho = baixo);
   * aperte **E** para trocar a exposição (auto, 1, 2, 3, 4, 6, 8 ms; a imagem some ~2 s) e **G** para o ganho;
     fique com a combinação de **maior contraste** em que o chão não fica estourado (branco abaixo de ~230);
   * aperte **A**: calibra e **salva** (branco, preto e a exposição/ganho escolhidos). `q` fecha.
   * O `seguir_linha.py` passa a usar a mesma exposição sozinho (aparece "Camera: exposicao ... (da calibracao)").
4. **Detecção empurrando o robô:** `make visao OPCOES="--log"` e empurre sobre reta, curva, cruzamento, X e fim de
   linha, olhando a janela; depois `make metricas`.

## Chassi novo: o que refazer (D-050)

Trocar o chassi muda a altura e o ângulo da câmera, a posição do eixo e, às vezes, a ligação dos motores. Antes da
pista, nesta ordem:

1. **Lados dos motores** (rodas no ar; só mexe depois do botão de largada): `make movimento OPCOES="--lados"`. A roda
   certa tem de girar em cada etapa; se trocar, ajuste `esp32.trocar_motores` no `config.json` (etapa 5a).
2. **Calibração de preto e branco** (a câmera mudou de lugar e a luz também): `make calibrar` (com monitor) ou
   `make calibrar-auto` (pelo SSH, com a linha e o chão visíveis embaixo).
2b. **Câmera torta** (não mexe nos motores): ponha o robô **sobre uma fita reta** de ~50 cm, com a fita exatamente no
   meio entre as rodas e o robô reto (encoste uma régua nas duas rodas de cada lado), e rode `make alinhar`. Ele
   mostra o desvio de cada faixa e grava `jetson/config/alinhamento.json`; o `make carro` passa a usar
   ("Camera alinhada" no início). Desvio acima de 0,15: endireite a câmera na mão e rode de novo.
   `make alinhar OPCOES="--desfazer"` volta ao meio da imagem.
3. **Distâncias do eixo** (não mexe nos motores):
   ```bash
   make distancias
   ```
   O programa pergunta o comprimento total do robô, a distância do **eixo das rodas** até o ponto mais de **trás** e
   o comprimento do box (27 cm). Depois, com o robô parado no chão claro e **sem a linha embaixo da câmera**:
   coloque uma fita preta **atravessada** (de lado a lado) à frente do robô, meça do **eixo** (centro da roda) até o
   **meio da fita**, digite o valor e repita em **4 a 6 posições**, da mais perto em que a fita ainda aparece inteira
   até ~45 cm. Enter vazio termina. Ele mostra a **distância cega**, o alcance de cada faixa, em que posição a visão
   já reconhece a fita como **entrada do box** e sugere `avanco_cm` e `box_cm` (robô centrado no box). Copie as duas
   linhas para dentro de `"controle"` no `config.json`.
4. **Pulsos por cm** (só se as **rodas** mudaram): robô no chão sobre uma fita reta,
   `make movimento OPCOES="--vel 0.3 --tempo 2 --giro 0 --pausa 5"`; meça quantos cm ele andou para a frente e divida
   os pulsos da linha `FRENTE` (o encoder que contou) por esses cm. Se der diferente de 36, coloque
   `"pulsos_por_cm": <valor>` em `"controle"`.
5. **Pista:** 3 voltas até o box e meça onde a traseira e a frente pararam; ajuste `box_cm` pela diferença.

**Mandar:** a saída da tela do `make distancias` (fica também em `dados/logs/distancias_*.txt` e vai no
`make diagnostico`).

## Etapa 0 — Preparar (uma vez)

1. Atualizar o código na Jetson. Precisa de internet (Wi-Fi):
   ```bash
   cd ~/Robocar && git fetch origin && git checkout -B claude/seguir-linha-pista origin/claude/seguir-linha-pista
   ```
2. Testes automáticos e preparação do sistema:
   ```bash
   make testes
   ```
   ```bash
   make preparar-jetson
   ```
   O `preparar-jetson` tira o gpsd e o ModemManager da porta da ESP32 e deixa o journal persistente. Depois:
   `sudo reboot`, espere ~1 min e entre de novo no SSH.
3. **Gravar o firmware da ESP32** desta branch (protocolo **v2**; motores com `INVERTER_E = true`), pela Arduino IDE no
   PC ([firmware/README.md](../firmware/README.md)). A Jetson e a ESP32 precisam da mesma versão.

**Critério:** `make testes` sem falhas; `preparar-jetson` mostra "camera: detectada" (se não, desligue tudo e
confira o cabo flat). **Mandar:** a saída do `make preparar-jetson`.

## Etapa 1 — Câmera: o que ela vê

Robô parado sobre a linha reta (pode ser fita isolante preta de 19–20 mm sobre EVA/cartolina clara):
```bash
make fotos SEG=1
```
Deixe ~5 s e aperte Ctrl+C. Ele mostra a pasta das fotos; traga 2 ou 3 para o PC.

**Distância cega** (define quanto o robô anda depois de a linha sumir): com o `make fotos SEG=0.5` rodando,
ponha uma tira de fita preta **atravessada** no chão, à frente do robô, e vá puxando-a em direção ao robô até ela
**sumir pela borda de baixo** da imagem. Meça com régua a distância da tira ao **eixo das rodas**.

**Critério:** a linha aparece embaixo, perto do centro, nítida; a linha azul-clara (início da região analisada)
fica acima da linha preta na metade de baixo. **Mandar:** 2 fotos (uma com a linha, uma com a tira atravessada) e
a distância cega em cm.

## Etapa 2 — Calibração e exposição

Com a linha e o chão claro visíveis na parte de baixo:
```bash
make calibrar-auto
```
Ele mostra branco, preto e **contraste** e salva uma foto em `dados/capturas/`.

* **Contraste ≥ 60:** ótimo, siga.
* **Contraste < 60** (em 22/11 deu 40): trave a exposição. No `config.json`, dentro de `"camera"`:
  ```json
  "exposicao_ns": 3000000, "ganho": 4, "trava_balanco_branco": true
  ```
  Rode `make calibrar-auto` de novo. Teste 2, 3 e 6 ms (`2000000`, `3000000`, `6000000`): fica o que der mais
  contraste **sem estourar o branco** (branco abaixo de ~230). Mais que 6 ms borra a imagem com o robô andando.
* Repita com a luz da sala acesa e apagada (e depois com a fita de LED, quando chegar).

**Mandar:** as linhas de resultado do `calibrar-auto` de cada tentativa e a foto da melhor.

## Etapa 3 — Detecção, empurrando o robô com a mão (sem motores)

ESP32 desconectada ou sem bateria. Sem ESP32, o programa já começa "seguindo" e só calcula os comandos:
```bash
make fotos SEG=0.5 OPCOES="--log"
```
Empurre o robô devagar sobre: reta, curva, **cruzamento de 90°**, **interseção em X** e **fim de linha**. Depois:
```bash
make metricas
```
Grave também um vídeo curto do mesmo trajeto, para eu ajustar a visão no PC:
```bash
make gravar OPCOES="--sem-janela"
```

**Critério:** nas fotos, os pontos verdes ficam sobre a linha; no cruzamento aparece **CRUZAMENTO** e os pontos
continuam na linha que o robô seguia; no fim da linha, "SEM LINHA: RETO" (estado AVANCANDO). "Quadros com a
linha" ≥ 95 % fora do fim. **Mandar:** `make diagnostico` (traz log e fotos) e o vídeo de `dados/gravacoes/`.

## Etapa 4 — Serial Jetson ↔ ESP32 (rodas no ar)

ESP32 no USB, bateria ligada, **rodas suspensas**:
```bash
make carro
```
Deve aparecer `ESP32: robocar_esp32,v2` e nenhum `ERRO`. Aperte e solte a largada: `>>> LARGADA`. Aperte de novo:
para. Ctrl+C fecha o programa e desarma na hora.

**Watchdog (T08):** arme de novo e, **noutra janela de SSH**, mate o programa sem aviso:
```bash
pkill -9 -f seguir_linha.py
```
As rodas têm de frear em 250 ms e o LED da ESP32 apagar em ~1 s (desarmou sozinho, sem a Jetson).

**Critério:** versão v2, sem `AVISO serial`; LED aceso armado; com o `pkill -9`, freia e o LED apaga. **Mandar:** a
saída do terminal (copiar e colar).

## Etapa 5 — Motores e encoders na bancada (rodas no ar)

```bash
make movimento OPCOES="--armar"
```
Frente, giro e ré, com os pulsos dos encoders de cada etapa.

* As duas rodas giram para a frente na "FRENTE"? Se uma girar ao contrário: `INVERTER_E/INVERTER_D` no
  `config.h` (gravar de novo).
* **Encoder esquerdo:** nos logs de 22/11 ele ficou em **0 em todas as corridas**. Se continuar 0: desligue, confira o
  cabo no J12 (A, B, −, +) e meça com o multímetro, girando a roda à mão, se A e B alternam entre ~0 e ~3,3 V (T06).

**Critério:** sentido certo nas duas rodas; os dois encoders contando e com o sinal coerente. **Mandar:** a saída do
terminal.

## Etapa 5a — Os lados: o comando "esquerda" chega na roda esquerda? (rodas no ar, 1 min)

Em 28/11 o robô virava para o lado **contrário** do comando (D-045). Antes de qualquer volta na pista:
```bash
make movimento OPCOES="--armar --lados"
```
Robô com as rodas no ar, olhando **por trás** (câmera apontando para longe de você). A tela avisa o que deve
acontecer em cada etapa: só a roda **esquerda**, só a **direita** e um giro para a **direita** (esquerda para a frente,
direita para trás).
* Girou a roda **errada** (a direita quando a tela diz "SO a roda ESQUERDA"): os motores estão nos conectores
  trocados. Abra o `config.json` (`nano jetson/config/config.json`) e, dentro de `"esp32"`, deixe
  `"trocar_motores": true` (ex.: `"esp32": {"porta": null, "trocar_motores": true}`). Rode de novo: agora tem de
  girar a roda certa. (Alternativa definitiva: trocar os cabos dos motores e dos encoders de lado na placa.)
* Girou a roda certa: não mude nada.

**Mandar:** a saída da tela e qual roda girou em cada etapa.

## Etapa 5b — Reta com as duas rodas iguais (trim)

**Só depois da 5a.** Com os lados trocados, o `trim` também agia no lado errado (em 28/11, `trim` 0,08 fez o robô
puxar **mais** para a esquerda).

Robô no chão, alinhado sobre uma fita reta de ~1 m (sem a câmera mandar nada):
```bash
make movimento OPCOES="--vel 0.3 --tempo 3 --giro 0 --pausa 8"
```
Na pausa, meça quanto o eixo saiu da fita para o lado. **Puxou para a esquerda: motor esquerdo mais fraco** → repita
com `--trim 0.05`, `0.10`... até andar reto (< 2 cm em 50 cm). Para a direita, use valores negativos. O valor que deu
certo vai no `config.json`: `"controle": {"trim": 0.08}` (por exemplo).

## Etapa 6 — Pista, devagar

**Só depois da 5a.** Velocidade padrão (`v_max` 0,15, ~24 cm/s). Prefira um fundo **liso e claro** (cartolina,
lona, piso sem juntas): no piso de cerâmica de 28/11 havia rejunte, veios e sombras grandes. Desde 29/11 a visão
descarta riscos finos (rejunte) e, com a linha perdida, só volta a seguir uma linha vista em 2 faixas por 2 quadros
seguidos (D-045). Robô no início da linha:
```bash
make carro OPCOES="--fotos 1"
```
Largada pelo botão. Ao terminar, Ctrl+C e `make metricas`. Faça um trecho por vez: reta → curva → cruzamento →
X → **fim da linha dentro de um box** de **27 × 17 cm** (resposta da organização: o tamanho do carro + ~1 cm de cada
lado; ver [01_regulamento.md](01_regulamento.md)).

**Box com contorno de fita (D-047):** ao reconhecer a entrada, a tela mostra `BOX: RETO`; ele anda `controle.box_cm`
(36 cm, pelo encoder) e para com `>>> PARADO: box (... cm desde a largada)`. Meça onde o **eixo** parou em relação à
borda de entrada (meta: ~10,7 cm para dentro). Parou antes: aumente `box_cm` no `config.json` pela diferença; passou:
diminua. Se ele **não** mostrar `BOX: RETO` e passar reto, mande o diagnóstico (fotos).

**Linha que só acaba (sem contorno):** o robô segue reto `controle.avanco_cm` (31 cm, pelo encoder; sem encoder,
`avanco_s`) depois de a linha sumir, freia e para. A linha
some da imagem **19,9 cm** à frente do eixo (medido em 28/11): 1,65 s a ~18 cm/s ≈ 30 cm, para o eixo parar ~10 cm
depois da borda de entrada de um box de 27 cm.
* Parou **antes** do box: aumente `avanco_s` (cada +0,1 s ≈ +1,8 cm a `v_avanco` 0,10; estimativa, confira).
* Passou do box: diminua.

**Critério:** completa cada trecho sem "linha perdida" e para dentro do box em 5 de 5 tentativas. **Mandar:**
`make diagnostico` de cada sessão (log + fotos dos eventos) e o que vocês viram (ex.: "no X ele virou para a
esquerda").

## Etapa 7 — Mais rápido

Suba `v_max` de 0,05 em 0,05, uma volta completa de cada vez. A partir de 0,40, confira se a roda de dentro levanta
nas curvas fechadas ([D-032](decisoes.md)). Meta: 20 voltas seguidas sem falha (T14). Congelar o código em 02/12.

**Mandar:** `make metricas` de cada velocidade.

### Na pista oficial (D-064), sem mexer no `config.json`

Bateria carregada (> 11,5 V: com 10,9 V ele fica lento e o ajuste não vale). Uma ou duas voltas por valor:
```bash
make carro PORTA=/dev/ttyUSB0 OPCOES="--ajuste controle.v_max=0.45"
```
Depois, sem o robô andar:
```bash
make decisoes
```
Compare o `--- RESUMO` de cada volta (velocidade média, "perdeu a linha N vez(es)"). Suba `v_max` de 0,05 em 0,05
enquanto ele completar a volta. Quando começar a perder a linha nas curvas fechadas, antes de desistir da velocidade:
1. Frear mais cedo: `--ajuste controle.severidade_max=0.45` (padrão 0,6; menor = freia com a curva menos fechada).
2. Virar mais forte: `--ajuste controle.kp=0.4` (padrão 0,30). Se ele começar a ziguezaguear na reta, volte.
3. Olhar mais à frente: `--ajuste controle.k_frente=0.3` (padrão 0,2).
Vários de uma vez: `OPCOES="--ajuste controle.v_max=0.5 --ajuste controle.severidade_max=0.45"`. O valor que der
certo vai para o `config.json`. Não ajuste para uma curva específica: o mesmo código tem de servir em qualquer pista.

Desde a D-070 a velocidade máxima da **reta confirmada** é `controle.v_reta` (0,70); `v_max` (0,50) vale fora dela. O
`--- RESUMO` mostra quanto tempo ele andou em reta confirmada. Para correr mais nas retas: `--ajuste controle.v_reta=0.8`;
se sair da linha logo depois de uma reta: `--ajuste controle.v_reta=0.6`.

## Reconhecimento guiado de uma pista (sem motores)

Para estudar uma pista inteira fora dela, sem o robô andar. Com a ESP32 ligada e a bateria conectada, na Jetson:
```bash
cd ~/Robocar && make guiado
```
Pode desconectar o SSH depois de ver "RECONHECIMENTO GUIADO" só se rodar assim (senão o programa morre junto):
```bash
cd ~/Robocar && nohup make guiado > /dev/null 2>&1 &
```
1. Leve o robô até a pista. O LED "código rodando" pisca devagar: esperando.
2. Ponha o robô na largada e **aperte a largada**: começa a gravar (vídeo + log) e o LED pisca rápido. A ESP32 arma e
   é desarmada na hora (2–6 ms de freio, as rodas ficam soltas); os motores recebem sempre 0 e **nunca andam**.
3. Empurre o robô com a mão pela pista inteira, da largada até dentro do box, no passo de uma caminhada lenta, com as
   rodas no chão e a câmera na altura normal.
4. **Aperte a largada de novo**: termina e salva. Dá para gravar outro trecho apertando de novo (cada trecho é um
   arquivo). Para sair: Ctrl+C, ou segure a largada 3 s parado (desliga a Jetson, como sempre; os arquivos já foram
   fechados).

Ficam vídeos em `dados/gravacoes/` e logs em `dados/logs/`; o vídeo é reprocessado no computador com qualquer versão do
código (`make video VIDEO=...`). Serve para achar box falso e trechos difíceis, não para decorar a pista: o mesmo código
tem de servir em qualquer pista. Sem a ESP32, `make gravar OPCOES="--sem-janela --log"` grava desde o início.

## Entender as decisões de uma volta (D-058)

Depois das voltas, na Jetson (não precisa do robô na pista):
```bash
make decisoes
```
Mostra, volta a volta, cada mudança de estado (SEGUINDO; AVANCANDO = seguir reto sem linha; BUSCANDO = girar
procurando; PARADO), com o tempo, a distância, o que a câmera via (−1 = linha toda à esquerda, 0 = no meio, +1 = toda à
direita; "perto" = faixa de baixo, "longe" = de cima) e o motivo. "perto e longe DISCORDAM" é o sinal de que uma faixa
pegou outra coisa (braço de cruzamento, outro trecho). Para um log antigo: `make decisoes LOG=dados/logs/<arquivo>.csv`.

## Depois de cada sessão

* Desligue a Jetson **antes** da chave: `sudo shutdown -h now` pelo SSH. Sem SSH (na prova), com o robô parado e
  o programa rodando, **segure a largada 3 s**: o LED da ESP32 pisca muito rápido e, quando fizer **2 piscadas por
  segundo** (ou apagar), pode desligar a chave. Faça o teste T15 uma vez para medir o tempo.
  A conexão SSH cai; espere mais **20 s** e só então desligue a chave. O LED verde da Jetson **não** apaga (ele fica
  no 5 V): não espere por ele.
* Anote em [06_testes.md](06_testes.md) (ou me mande que eu anoto).
