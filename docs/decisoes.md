# Registro de decisões técnicas

Formato curto (inspirado em ADR): contexto → decisão → consequências. Decisão nova = nova entrada; decisão revista = marque a antiga como **substituída por D-xxx**.

---

### D-001 — Câmera na Jetson, ESP32 como controladora escrava
*09/11/2026 · aceita*
**Contexto:** a categoria Micro tem cruzamentos, interseções fora de 90°, bifurcações, curvas de raio 100 mm e exige parar no box. A equipe já tinha Jetson, câmera e código.
**Decisão:** a visão e a decisão de trajetória ficam na Jetson; o PWM, os encoders, a bateria, a largada e o watchdog ficam na ESP32.
**Alternativa descartada (por ora):** só ESP32 + barra IR. É mais leve e rápida, mas pior em interseções e bifurcações, e exigiria refazer tudo. Plano B se a latência medida inviabilizar velocidades úteis.
**Consequências:** mais massa e latência; ganho em antecipação de curvas e robustez em cruzamentos.

### D-002 — 3S com dois conversores XL4016 (5,2 V Jetson / 6,0 V motores)
*09/11/2026 · aceita*
**Contexto:** o DRV8833 aceita no máximo 10,8 V; a regra limita o motor a 12 V; a 3S cheia tem 12,6 V. O UBEC Hobbywing do CSV custava R$ 199,90 e estava fora de estoque.
**Decisão:** 2× XL4016 (R$ 29,90 cada), um por trilho, com limite de corrente ajustado.
**Consequências:** são volumosos (65 × 46 × 24 mm) e de massa não declarada; têm peças intercambiáveis. Se a medição mostrar corrente baixa nos motores, um LM2596 pode substituir o do trilho de 6 V.
**Revisão:** o trilho dos motores passou para 7,2 V em D-019.

### D-003 — Detecção por faixas com previsão e limiar adaptativo
*09/11/2026 · aceita*
**Contexto:** o original (maior contorno + centroide, limiar fixo) errava em interseções em X (erro de −0,203 no teste) e falhava com outra iluminação.
**Decisão:** faixas horizontais, segmento mais próximo da posição prevista, rejeição de faixas largas e de saltos, limiar = razão calibrada × percentil 90 da ROI.
**Consequências:** robusto nos casos testados (sintéticos). Sombra forte e reflexos ainda precisam de teste real. O modo `otsu` fica disponível.

### D-004 — Pipeline de câmera de baixa latência
*09/11/2026 · aceita*
**Decisão:** 1280 × 720 @ 60 → 320 × 180 GRAY8 no nvvidconv; appsink com fila de 1 quadro; fallbacks automáticos.
**Consequências:** o modo 60 fps pode ter campo de visão diferente do 1640 × 1232 @ 30. Validar no teste T11.

### D-005 — Protocolo texto com checksum e watchdog em dois níveis
*09/11/2026 · aceita*
**Decisão:** mensagens `$...*HH` legíveis no monitor serial; versão negociada (`V`); watchdog freia em 250 ms e desarma em 1 s.
**Consequências:** ~20 bytes por comando, o que é suficiente a 115200 baud. Uma pausa curta da Jetson só freia o robô; uma pausa longa exige nova largada.

### D-006 — Controle de direção na Jetson; ESP32 em malha aberta (fase 1)
*09/11/2026 · aceita*
**Decisão:** o PD fica em Python (ajuste rápido na pista). A ESP32 aplica o PWM com rampa e informa os encoders.
**Próximo passo:** PI de velocidade por roda na ESP32 (protocolo v2), quando os encoders estiverem validados (T07).

### D-007 — Bateria RoboCore 3S 1100 mAh em vez da Tattu 1300 mAh
*09/11/2026 · aceita*
**Contexto:** a autonomia necessária é baixa (volta < 1 min; estimativa de 30–45 min por carga). Pico de ~4,3 A.
**Decisão:** RoboCore 3S 1100 mAh 20C, com 70 g contra 122 g, no mesmo pedido dos motores.
**Consequências:** a Tattu (Helitec) sairia R$ 1,05 mais barata no total, mas com um terceiro pedido e +52 g.

### D-008 — Pinagem da ESP32 (base: planilha da equipe)
*09/11/2026 · aceita*
**Decisão:** adotada a pinagem da equipe, com uma mudança: motor direito IN2 no **GPIO13** em vez do GPIO14, que emite PWM durante o boot. A fonte única é `firmware/robocar_esp32/config.h`.

### D-009 — Compras em 2 lojas, Smart Kits por Sedex
*09/11/2026 · aceita*
**Decisão:** RoboCore (motores, bateria, segurança) + Smart Kits (eletrônica, rodas, carregador, fios). Sedex na Smart Kits, a ~R$ 23 a mais que o PAC, por chegar ~5 dias úteis antes num cronograma em que a montagem é o caminho crítico. Fonte de bancada do laboratório no lugar da fonte 5 V.
**Consequências:** R$ 694,02 com fretes (Smart Kits simulado; RoboCore estimado) e saldo de R$ 105,98. Detalhes em [compras/README.md](../compras/README.md).

### D-010 — Estrutura do repositório
*09/11/2026 · aceita*
**Decisão:**
* biblioteca `jetson/robocar/` separada dos programas;
* parâmetros com fonte única (`PADRAO`) e validação;
* testes `unittest` (rodam no Python 3.6 sem dependências extras);
* `Makefile` como ponto de entrada;
* documentação numerada e este registro de decisões;
* originais em `legado/`;
* dados de teste fora do git.
**Convenções:** [CONTRIBUTING.md](../CONTRIBUTING.md).

### D-011 — Encoders em 5 V com conversor CD4050B
*14/11/2026 · substituída por D-018*
**Contexto:** a RoboCore não informa a tensão do encoder; a única medida dela é a saída a ~5 V (5,28 Vpp no osciloscópio). Encoders N20 Hall de outros fabricantes (Waveshare, ficha BJ-N20 da SparkFun) aceitam 3,3 ou 5 V e saem com nível igual à alimentação. A ESP32 não tolera 5 V nos GPIOs.
**Decisão:** alimentar os encoders com 5 V de um 78L05 na placa e converter A/B para 3,3 V com um CD4050B alimentado em 3,3 V (a TI garante entrada acima do VCC). Pull-up de 10 k no lado de 5 V.
**Consequências:** o encoder trabalha na condição medida pela loja e a ESP32 nunca recebe mais que 3,3 V, seja qual for o tipo de saída do encoder. Divisor resistivo foi descartado porque o pull-up interno do encoder é desconhecido e poderia derrubar o nível alto abaixo de 2,48 V (0,75 × VDD). Custo: CD4050B, soquete DIP-16, 78L05 e 4 resistores.

### D-012 — Biblioteca KiCad própria para ESP32 DevKit V1 e DRV8833
*14/11/2026 · aceita*
**Contexto:** a DevKit V1 de 30 pinos e o módulo DRV8833 não existem nas bibliotecas nativas do KiCad 10 (a da Espressif só tem a DevKitC de 38 pinos). O SnapEDA tem a DevKit V1 da DOIT, mas exige login e bloqueia acesso automático; bibliotecas da comunidade têm erro conhecido de distância entre fileiras.
**Decisão:** `hardware/placa_esp32/lib/` com símbolo, footprint e 3D simplificado feitos a partir de medidas com fonte citada (README da placa); soquetes com modelos 3D nativos. Sem scripts no repositório: a biblioteca é editada pelos editores do KiCad.
**Consequências:** a distância entre fileiras (ESP32 25,40 mm pelo desenho DOIT; DRV8833 15,24 mm estimada) precisa ser medida nas peças antes de fabricar.

### D-013 — Ponte espelhada nos DRV8833
*14/11/2026 · aceita*
**Contexto:** no módulo, a fileira de entradas é IN4, IN3, GND, VCC, IN2, IN1 (de cima para baixo). Com IN1 da ESP32 (GPIO25, acima do GPIO26) indo para IN1/IN3, as duas linhas se cruzariam na placa de face simples.
**Decisão:** `PIN_x_IN1` vai em IN2+IN4 e `PIN_x_IN2` em IN1+IN3; o M+ do conector sai de OUT2+OUT4. Nenhum GPIO mudou.
**Consequências:** pela tabela-verdade do DRV8833 (TI), trocar entradas e saídas juntas é só renomear a ponte: o sentido de giro continua o mesmo. O ajuste fino do sentido continua sendo `INVERTER_E/INVERTER_D` no teste T05.

### D-014 — Placa de face simples com plano de GND e jumpers
*14/11/2026 · substituída por D-015*
**Contexto:** a equipe corrói a placa em casa, face simples, PTH. Em modo paralelo, as ilhas do DRV8833 alternam de rede, o que impede ligar tudo numa camada só.
**Decisão:**
* placa de 130 × 105 mm com cobre embaixo e plano de GND;
* trilhas de 2,5 mm (bateria), 1,5 mm (motores), 1,2 mm (GND) e 0,7 mm (sinais), com folga de 0,4–0,5 mm;
* 15 jumpers de fio do lado dos componentes;
* entrada sem uso do CD4050B no +3V3 em vez do GND, e 78L05/BC337 em TO-92 de pernas a 2,54 mm.
O roteamento foi automático e conferido pelo DRC do KiCad (com paridade com o esquemático).
**Consequências:** o DRC deu 0 violações, mas a placa não foi fabricada. Os jumpers do +6V_MOT usam cabinho de 0,75 mm². Uma revisão humana do traçado antes de corroer é recomendada.

### D-015 — Placa v0.4 para corrosão manual: trilha mínima de 1 mm e ilhas grandes
*17/11/2026 · substituída por D-017* (as regras de corrosão manual continuam valendo)
**Contexto:** a placa vai ser corroída à mão (transferência térmica), em face simples. Trilhas de 0,7 mm com folga de 0,4 mm e ilhas da biblioteca padrão são arriscadas nesse processo, e 15 jumpers dão trabalho.
**Decisão:** refazer o traçado com trilha mínima de 1,0 mm (motores 1,5 mm, bateria 2,5 mm), folga de 0,5 mm, pegadas `_SoldaManual` (ilha maior, mesmo furo e passo), TO-92 triangular e só curvas de 45°. O traçado usa o cobre por baixo dos módulos (ESP32 e DRV8833 ficam elevados nos soquetes) e por dentro do soquete do CD4050, e resistores como ponte. J2 (4 pontos do XL4016 #2) virou J2 (entrada) + J4 (saída de 6 V, entre os DRV8833).
**Consequências:** placa de 103 × 95 mm (era 130 × 105) e 11 jumpers (eram 15; só um de cabinho). DRC sem erros de cobre e paridade esquema × placa conferida pino a pino; ERC a rodar no KiCad 10. Não fabricada. Detalhes em [hardware/placa_esp32/](../hardware/placa_esp32/).

### D-016 — Encoder esquerdo: A no GPIO33, B no GPIO32
*17/11/2026 · substituída por D-017*
**Contexto:** na face simples, com a ordem dos pinos do conector do motor e do CD4050, o par A/B do encoder esquerdo chegaria à ESP32 cruzado.
**Decisão:** trocar os dois GPIOs no `config.h` (`PIN_ENC_E_A = 33`, `PIN_ENC_E_B = 32`) em vez de gastar um jumper.
**Consequências:** comportamento igual (o firmware lê A e B pelos nomes). Quem usar a placa v0.3 precisa voltar aos valores antigos.

### D-017 — Placa v0.5: só ESP32 + drivers, embaixo da Jetson
*18/11/2026 · aceita*
**Contexto:** a v0.4 (103 × 95 mm, 11 jumpers) juntava distribuição de energia, conversor de nível e buzzer. No carro, a placa fica no 1º andar, embaixo da Jetson (100 × 80 mm), enquanto a bateria e os XL4016 ficam perto do eixo traseiro. A equipe quer o carro rápido e simples, sem comprar peças de novo.
**Decisão:**
* na placa, só o que liga na ESP32 ou nos drivers: ESP32, 2 DRV8833 com 470 µF cada, pontos de solda dos motores, encoders, VBAT e largada, divisor da bateria e pull-downs do nSLEEP;
* fusível, chave e XT60 no chicote, numa plaquinha perfurada perto da bateria (com os clips de porta-fusível já comprados);
* ESP32 com o USB para a borda esquerda; a fileira de baixo (GPIO23…3V3) desce para os drivers e a de cima passa por baixo da ESP32 até o bloco dos encoders, junto com o 3V3;
* pinagem escolhida pelo traçado: motores 16/17 e 19/21, nSLEEP 4 e 18, encoders 32/33 e 25/26, bateria 36, largada 23;
* mesmas regras de corrosão manual da D-015 (trilha ≥ 1 mm, folga 0,5 mm, ilhas `_SoldaManual`, curvas de 45°).
**Consequências:** 80 × 67 mm e só 2 jumpers (IN1+IN3 de cada driver, embaixo do módulo; inevitáveis porque GND e VCC ficam entre os pares na fileira do módulo). DRC sem erros de cobre e paridade esquema × placa OK. O firmware mudou de pinos (`config.h`). Sobram CD4050B, 78L05, BC337, buzzer e KF2510 da lista da v0.4. Não fabricada.

### D-018 — Encoders em 3,3 V, direto na ESP32
*18/11/2026 · aceita*
**Contexto:** a D-011 previa 78L05 + CD4050B porque a única medida da RoboCore é com o encoder em 5 V. Encoders Hall de N20 do mesmo tipo são vendidos para 3,3–5 V (Waveshare, Olimex, Abra), com a saída no nível da alimentação; a placa do encoder da RoboCore tem 2 sensores Hall e 2 resistores (pull-ups).
**Decisão:** alimentar os encoders pelo 3V3 da DevKit (J12, J13) e ligar A/B direto nos GPIOs 32/33 e 25/26 (com INPUT_PULLUP).
**Consequências:** sai o conversor de nível e o 78L05 (menos peças e jumpers). Risco: o sensor não funcionar em 3,3 V. Teste T06 assim que os motores chegarem, **antes de corroer a placa**. Plano B: alimentar o encoder em 5 V (pino VIN da DevKit) e voltar ao CD4050B numa plaquinha perfurada entre o cabo e J12/J13.

### D-019 — Motores em 7,2 V
*18/11/2026 · aceita*
**Contexto:** o N20 é de 6 V, mas a RoboCore informa faixa de 3–9 V; a regra permite até 12 V; o DRV8833 aceita até 10,8 V. A rotação é proporcional à tensão.
**Decisão:** XL4016 #2 ajustado em 7,2 V (limite de corrente ~4 A), um DRV8833 em paralelo por motor.
**Consequências:** +20 % de velocidade (≈ 1,37 m/s em carga, estimado) e o limite diferencial na curva de R100 fica no mesmo nível do de aderência. Stall sobe para ≈ 1,9 A por motor, abaixo dos 2,4 A do DRV8833 em paralelo. Desgaste maior das escovas: levar motor reserva se sobrar saldo. `DUTY_MAX_PCT` continua 100 % (dá para limitar por software se esquentar).

### D-020 — Um GPIO de nSLEEP por driver, com pull-down de 10k
*18/11/2026 · aceita*
**Contexto:** na face simples, os pinos EEP dos dois módulos ficam em cantos opostos do traçado e ligar os dois no mesmo GPIO custaria um jumper. Alguns módulos DRV8833 trazem pull-up do EEP para o VCC (7,2 V), o que levaria tensão acima de 3,3 V ao GPIO com a ESP32 desligada ou no boot.
**Decisão:** EEP do driver esquerdo no GPIO4 e do direito no GPIO18, cada um com 10k para o GND; o firmware escreve os dois juntos.
**Consequências:** com um pull-up de 47k no módulo, o EEP fica em ≈ 1,3 V no boot (seguro para a ESP32, abaixo do nível alto de 2 V do DRV8833); com o jumper de solda EEP–VCC do módulo fechado, é preciso abri-lo (medir antes). O buzzer saiu da placa (`PIN_BUZZER = -1`).

### D-021 — Placa face simples "de verdade" no KiCad e 3D só nativo ou baixado
*18/11/2026 · aceita*
**Contexto:** a placa é de fenolite com cobre só embaixo, mas o projeto tinha os 2 jumpers desenhados como trilhas em F.Cu com 4 vias, as pegadas não estavam ligadas aos símbolos do esquemático e o 3D da ESP32 e do DRV8833 eram caixas desenhadas à mão. Uma revisão feita por outra IA apontou problemas parecidos (e outros que não procedem; ver [hardware/placa_esp32/README.md](../hardware/placa_esp32/README.md#revisão-de-1811-v051)).
**Decisão:**
* jumpers de fio viram componentes (símbolo nativo `Jumper:Jumper_2_Bridged`, pegada `Jumper_Fio_P8.86mm_SoldaManual`); o lado do IN3 ganha rede própria (`ME_IN2_JP`, `MD_IN2_JP`);
* regras no `placa_esp32.kicad_dru` proíbem trilha/zona em F.Cu e qualquer via (o KiCad exige 2 camadas no projeto);
* toda pegada ligada ao seu símbolo pelo UUID; furos de fixação "só na placa";
* modelos 3D: só nativos do KiCad ou baixados do fabricante. ESP32 = STEP de 30 pinos baixado pela equipe (a pegada de 38 pinos que veio junto não é usada); DRV8833 = só as barras fêmea nativas.
**Consequências:** cobre e furação iguais aos da v0.5 (a arte de transferência não muda). DRC 0 violações e paridade esquema × placa OK, conferidos por `make drc`; saídas refeitas por `make placa`. O STEP da placa ficou maior (~19 MB) por causa do modelo detalhado da ESP32.

### D-022 — Placa v0.6: 72,5 × 63 mm, furos nos cantos, GND da ESP32 por alívio térmico
*18/11/2026 · aceita*
**Contexto:** na v0.5 os pinos GND da ESP32 (14 e 29) só chegavam ao plano por tocos de trilha fora do centro, porque o plano não tinha espaço para formar 2 raios de alívio térmico. Os furos de fixação estavam em posições irregulares (dois deles longe dos cantos) e a placa tinha espaço sobrando.
**Decisão:** refazer posicionamento e roteamento mantendo as ligações: fileira de cima da ESP32 em y = 3,8 mm (faixa de plano por cima) e SLEEP_E 1 mm mais baixo (faixa de plano por baixo), raios a 0°/90° nos pinos 14 e 29; furos M3 nos 4 cantos a 3,5 mm das bordas; módulos, capacitores e fios aproximados até o limite das regras de corrosão manual da D-015.
**Consequências:** 72,5 × 63 mm (−15 % de área). DRC 0 violações sem tocos (mínimo de 2 raios conferido), paridade esquema × placa OK, só 0/45/90°. O H4 fica embaixo da ponta USB da ESP32: apertar os parafusos antes de encaixá-la. Chassi refeito com os furos novos (só o andar 1 muda). Coordenadas dos jumpers e da BOM mudaram.

### D-023 — Placa v0.7: USB da ESP32 para a frente do carro
*18/11/2026 · aceita*
**Contexto:** na v0.6 o USB da ESP32 apontava para a lateral esquerda, a ~6 mm da parede; o plugue só entrava passando pela janela da parede.
**Decisão:** girar o layout inteiro da v0.6 em 90° (sentido horário): a ESP32 fica em pé com o USB na borda de cima (frente do carro), placa de 63 × 72,5 mm; no chassi a frente da placa vai a x = 124 mm e a janela de USB das paredes sai. Girar o layout validado, em vez de rotear de novo, mantém o cobre que já passava em todas as verificações.
**Consequências:** fios dos motores chegam pela lateral esquerda da placa e encoders/VBAT pela traseira. A traseira da placa fica a 2,5 mm da bateria (medida estimada: conferir). Coordenadas da BOM e dos jumpers mudaram; furos do andar 1 mudaram (cortar de novo se já cortado).


### D-024 — Placa v0.8 espelhada: lado esquerdo = motor esquerdo, lado direito = motor direito
*19/11/2026 · aceita*
**Contexto:** a equipe vai pôr a bateria no meio do carro (peso entre as rodas) e a placa atrás, em cima do eixo. Na v0.7 os fios dos dois motores chegavam pela mesma lateral e os encoders pela traseira, cruzando o carro. Também foi pedido: ilhas maiores para soldar (sem mudar furo nem passo), trilhas ≥ 1 mm calculadas para a corrente, saída reta das ilhas, gotas (teardrops), ilhas cercadas pelo plano de GND e nenhuma curva de 90°.
**Decisão:**
* placa de **80 × 70 mm** (depois 80 × 73, ajuste da equipe) espelhada: ESP32 em pé no meio (USB para trás, antena para a frente com área sem cobre embaixo); U2, J10, J12, C1 e J2 à esquerda; U3, J11, J13, C2 e J3 à direita;
* **pinagem nova da ESP32** para cada coluna atender um lado: motor E 33/25, nSLEEP E 32, encoder E 26/27; motor D 19/21, nSLEEP D 18, encoder D 17/16; bateria 36; largada 4; LED 2 (`config.h` atualizado);
* encoders na ordem **A, B, −, +** (J12/J13); **3º jumper** (JP3, nSLEEP do U3); resistores de passo 7,62 mm, R2–R4 embaixo da ESP32;
* ilhas retangulares arredondadas, alongadas só no sentido que não aproxima o pino vizinho; sinal 1,0 mm (≈ 2,4 A) e potência 1,5 mm (≈ 3,2 A contra 1,9 A de pico; IPC-2221, 35 µm, +10 °C); curvas chanfradas a 45°; 62 gotas; alívio térmico com ≥ 2 raios;
* a placa é gerada por `ferramentas/montar_placa_v08.py` a partir do esquemático (tabelas de posição e de rotas).
**Consequências:** DRC 0 e paridade OK (`make drc`). 3 jumpers de fio (eram 2). R2, R3 e R4 têm de ser soldados antes das barras fêmea (ficam embaixo da ESP32) e ser de 1/4 W. O chassi (`mecanica/chassi/`) ainda está com a placa v0.7: refazer quando a posição da bateria e da placa estiver fechada (placa sobre o eixo com espaçadores de ~15 mm). Faltam comprar barras fêmea e fenolite ([LISTA_DE_SOLDAGEM.md](../hardware/placa_esp32/LISTA_DE_SOLDAGEM.md)).

### D-025 — GND dos drivers por trilha, não pelo plano
*19/11/2026 · aceita*
**Contexto:** no ajuste da equipe, o GND dos módulos DRV8833 foi ligado ao plano por um toco de trilha (o pino fica entre VCC e IN3 e não recebe 2 raios de alívio térmico). Medido no plano, o caminho do driver até o fio de GND e o 470 µF ficava com 0,4–0,5 mm de largura no trecho mais estreito.
**Decisão:** o GND de cada driver é uma trilha de 1,5 mm até o 470 µF e o fio de GND do XL4016, por fora do VM. O plano volta para folga de 0,6 mm, largura mínima de 1,0 mm e raios de 1,0 mm. Mantidos os outros ajustes da equipe (80 × 73 mm, Y do motor, resistores no meio da ESP32, J2 alinhado com o C1).
**Consequências:** a corrente do motor (até 1,9 A) volta direto ao fio sem passar pelo plano embaixo da ESP32. O trecho mais estreito do GND, do driver até o fio, ficou com 1,5 mm. DRC 0 e paridade OK. Esquemático com PWR_FLAG em VM_E, VM_D e GND e tudo na grade de 1,27 mm (ERC do KiCad 10 sem os 3 erros e os 98 avisos; rodar de novo para confirmar).

### D-026 — Chassi v3: Jetson baixa sobre a bateria, caixa traseira com tampo da ESP32 e quilha central
*25/11/2026 · substituída por D-031* (substitui o arranjo da v1 em `mecanica/chassi/`)
**Contexto:** a v1 ficou bamba (paredes paralelas sem travessa, sem parafuso embaixo, rasgo folgado), maior que o
necessário e com furos errados; a Jetson (141 g, a peça mais pesada) ia no 2º andar. Com apoio em 3 pontos, o carro
tomba em torno da linha roda–esfera: a ~46 mm de altura de CG, ele tombaria (0,97 g) antes de escorregar (μ ≈ 0,9)
numa curva de R100 feita rápido demais.
**Decisão:** ([mecanica/chassi_v3/](../mecanica/chassi_v3/))
* Jetson baixa (placa a 38 mm do chão), à frente do eixo, com os 100 mm no sentido do carro e as portas para a esquerda;
* bateria embaixo da Jetson, num túnel que sai pela frente, travada por um pino;
* caixa traseira fechada com os 2 XL4016 no chão (bornes para o eixo, trimpots reguláveis por cima através do tampo)
  e tampo removível com a placa da ESP32 sobre o eixo e a placa de desligar;
* quilha central (espinha de MDF em pé) ligando a caixa ao piso da frente; pisos sobrepostos (traseiro z 12–15,
  dianteiro z 15–18) que nivelam o carro com a esfera de 15 mm;
* fusível logo depois do XT60 (na frente) e chave na parede direita; o XT60 do chassi fica num pigtail curto (par solto).
**Alternativas comparadas** (mesmas peças e massas, `fonte/analise.py`): Jetson no andar de cima (CG 45,5 mm, tomba
com 0,97 g, 246 mm) e Jetson no piso com a bateria atravessada na frente (CG 33,1 mm, mas 252 mm > 250).
**Consequências:** 240 × 140 × 154 mm, 633 g estimados, CG a 36 mm, 86 % do peso nas rodas, tomba só com 1,11 g.
Empina acima de 0,47 g (D-030). 52 verificações automáticas e 28 testes negativos. Cortar o pente primeiro: 10
medidas estimadas ainda mudam o corte (`make chassi-cortar` barra até serem conferidas).

### D-027 — Rodas de 42 mm mantidas; bitola de 104 mm
*25/11/2026 · aceita*
**Contexto:** foi pedido rever a roda (velocidade, torque, vão livre, aderência, esfera, limite em curva).
**Decisão:** manter as 42 × 19 mm (já compradas) e a bitola de 104 mm.
**Por quê:** em R100 o limite é o pneu no tapete (~0,94 m/s com μ = 0,9), não o motor; a de 42 mm dá 1,98 m/s em vazio
e 19 N de partida (4× o que o pneu passa ao chão). A de 32 mm (StickyMAX) fica limitada pelo diferencial (0,96 m/s em
R100) e deixa a esfera de 15 mm 5 mm alta; a de 48 mm só ganha nas retas acima de ~1,6 m/s (hoje o controle roda a ~0,7 m/s)
e a de 65 mm passa a tombar antes de escorregar. Pneu mais aderente (μ > 1,0) também faria tombar antes de escorregar.
**Consequências:** nada a comprar. Se o T12 medir μ > 1,0, limitar a velocidade na curva por software (~0,9 m/s em R100).

### D-028 — Botão de desligar a Jetson no J41 e LED "pode desligar a chave"
*25/11/2026 · aceita*
**Contexto:** o desligamento pela largada segurada 3 s depende do `seguir_linha.py` e do USB da ESP32; nenhum LED
indica com certeza que a Jetson terminou (o LED verde da Jetson fica no 5 V; a ESP32 segue alimentada pelo USB).
Desligar a chave cedo demais corrompe o microSD.
**Decisão:** placa extra pequena ([hardware/placa_desligar/](../hardware/placa_desligar/)) no tampo: botão no J41 pino 18
(gpio15, pull-up externo) e LED vermelho por BC337 no pino 16 (gpio232). Serviço próprio `botao-desligar.service`
(root, sysfs): segurar 2 s → `poweroff`. O LED acende quando o Linux sobe e **nunca é apagado por software**: só apaga
quando o módulo corta a própria energia → "apagou = pode desligar a chave". Só arma depois de ver o botão solto 0,5 s
(fio em curto não desliga a Jetson no boot). A largada segurada 3 s continua como reserva.
**Descartadas:** header J50 (pinagem da B01 não confirmada; fica embaixo do módulo), botão extra na ESP32 (mudaria a
placa v0.8, que fica como está).
**Consequências:** 8 testes automáticos com GPIO falso; `make servico` instala os dois serviços. Falta o teste na Jetson (T15).

### D-029 — Temperatura: sem ventoinha por padrão; decidir pelo `tegrastats`
*25/11/2026 · aceita*
**Contexto:** dissipador passivo da Jetson aguenta 10 W a 25 °C; o pipeline atual gasta ~4 ms por quadro. XL4016 #1
perde ~1,4 W a 2 A.
**Decisão:** nada em cima do dissipador (25 mm livres, verificado); MAXN se o `tegrastats` ficar ≤ 70 °C em 15 min de
`make carro`; senão medir o modo 5 W e, só se não servir, ventoinha 4010 de 5 V no J15. Caixa dos XL4016 com entrada de
ar pela frente e saída pelas 2 janelas da parede traseira (as únicas aberturas "de ar" do chassi).
**Consequências:** teste T16. A ventoinha não exige mudar o chassi.

### D-030 — Limite de aceleração na Jetson (`controle.acel_max`)
*25/11/2026 · aceita*
**Contexto:** com o CG do v3 (x 16,8 mm à frente do eixo, z 36,1 mm) a esfera sai do chão acima de 0,47 g; a largada
pedia 0 → `v_max` num quadro (tração limitada a ~0,77 g).
**Decisão:** limitar só a **subida** da velocidade comum no controlador: `acel_max` = 2,0 por segundo (≈ 0,4 g com a roda
de 42 mm). Frear e virar continuam imediatos. A rampa do firmware (por roda) não foi mexida: apertá-la deixaria a
direção lenta.
**Consequências:** na largada, 0 → 0,35 leva 0,18 s. 2 testes novos; a simulação do firmware passa a conferir o PWM depois
da rampa. Se a pesagem mudar o CG, recalcular (`make chassi-verificar` mostra o "empina com").

### D-031 — Chassi v4: 3 andares (XL4016 e bateria / Jetson / ESP32)
*26/11/2026 · aceita* (substitui a D-026; a bitola da D-027 passa de 104 para 124 mm)
**Contexto:** o v3 media 240 mm, de novo perto do limite de 250 (problema que a equipe já tinha com o modelo antigo).
A equipe pediu 3 andares: a Jetson num, os XL4016 noutro e a ESP32 noutro.
**Decisão:** ([mecanica/chassi_v4/](../mecanica/chassi_v4/))
* andar 1: motores, os 2 XL4016 à frente do eixo (bornes para o eixo, trimpots para a frente sob furos de 7 mm do
  andar 2) e a bateria atravessada atrás da roda, saindo pela direita (pino de trava por trás, XT60 em pé na ponta);
* andar 2: Jetson de través (100 mm na largura), portas para trás: os plugues P4 e USB ficam dentro do comprimento;
  placa do fusível atrás dela; o andar sai com a Jetson parafusada (4 M3, porcas presas);
* andar 3: placa da ESP32 (largada, LED, USB e EN/BOOT por cima), placa de desligar ao lado e mastro curto da câmera
  na frente; sai com 4 M3 sem mexer na Jetson;
* chave na parede de trás do berço; bitola de 124 mm (a largura passa a ser definida só pelas rodas: 143 mm).
**Alternativas** (mesmas peças, `analise.md`): Jetson no 3º andar (CG 57 mm, tomba com 0,67 g, largada embaixo da
Jetson); Jetson no piso e XL4016 no 2º (tomba com 0,87 g, mas +15 mm e XL4016 aquecendo em cima do dissipador).
**Consequências:** 162 × 143 × 160 mm (−78 mm), 657 g, CG a 49,8 mm, tomba com 0,77 g (D-032). 51 verificações e
30 testes negativos; 2 chapas de 390 × 270. Os fios do VM já soldados precisam de ≥ 210 / 150 mm; o cabo dos motores
precisa de ~125 mm (medir).

### D-032 — Curva limitada a 0,65 g (R100 a no máximo 0,80 m/s)
*26/11/2026 · aceita*
**Contexto:** com 3 andares o carro tomba (levanta a roda de dentro) com 0,77 g, antes de escorregar (~0,9 g). Uma
curva de R100 feita a 0,94 m/s (o limite do pneu) tombaria o carro.
**Decisão:** a aceleração lateral máxima é limitada pelo software a 0,65 g (`A_LAT_MAX` no modelo; a verificação exige
tombar só acima de 1,15 × esse valor). Na pista: **R100 a no máximo 0,80 m/s**, ou seja, `v` ≤ ~0,40 na escala do
controle (1,0 ≈ 1,98 m/s) quando a linha está curva. Hoje `v_max` = 0,35 (≈ 0,7 m/s), dentro do limite. Ao subir
`v_max` acima de 0,40, manter `v_min` ≤ 0,40 e conferir no T12 que a roda de dentro não levanta.
**Consequências:** na pista sintética a volta fica ~1 s mais lenta que a do v3 sem teto de controle (13,6 × 12,6 s); com
o teto real do controle (~1,2 m/s) a diferença some. Se a pesagem subir o CG, o limite cai junto (`make chassi-verificar`).

### D-033 — Luz própria na câmera e LED "código rodando" na placa de interface
*27/11/2026 · aceita (peça da luz a confirmar)*
**Contexto:** o professor sugeriu luz em cima da câmera para não depender da iluminação do local. FATO: a única
calibração registrada (22/11) teve contraste de 40 níveis (branco 106, preto 66), abaixo do aviso de 60, e foi a
causa dos 46 % de cruzamentos falsos. A equipe também pediu LEDs de "Jetson ligada", "câmera ligada" e "código certo
rodando".
**Decisão:**
* **Luz:** fita LED 5 V branca fria 2835 (2 trechos, 6 LEDs) ou 4 LEDs brancos 5 mm, **nos 5 V regulados** (J41
  pino 2), chaveada por IRLZ44N (no módulo da luz, D-034) no J41 pino 15 (gpio194). O `seguir_linha.py` e o `calibrar.py` acendem a luz
  **antes** de abrir a câmera (a exposição já converge com a luz) e apagam ao sair; com 5 quadros seguidos sem imagem
  ela apaga. Assim a própria luz é o indicador de "câmera ligada" (sem LED a mais).
* **Amarelo** no J41 pino 19 (gpio16) por BC337: pisca 1 Hz esperando a largada, 4 Hz andando, para se o programa
  fechar ou travar. Só o `seguir_linha.py` pisca, então "piscando" = o programa certo está rodando.
* **Vermelho** (D-028) continua sendo "Jetson ligada / pode desligar a chave".
* O serviço `botao-desligar` (root) exporta os pinos 15 e 19 em 0 e libera a escrita: o programa do robô segue sem
  sudo. Sem os pinos (PC, serviço velho) os LEDs viram no-op com um aviso; o robô anda igual.
* A placa extra cresce de 30 × 18 para 40 × 18 mm (16 × 7 furos); o andar 3 do v4 foi refeito e passa nas 51
  verificações. A placa da ESP32 não muda.
**Alternativas:** LED por resistor direto no pino (o TXB0108 do J41 não aguenta carga); BC337 para a luz (~0,2 mA na
base só liga ~20 mA); luz de 12 V na bateria (brilho cai com a carga e a calibração deixa de valer); 3 LEDs
indicadores separados (o de câmera repetiria a luz); luz PWM (pode bater com o obturador e criar faixas na imagem).
**Riscos:** reflexo da luz no tapete aparecer como branco estourado (testar no T19, difusor); consumo da luz no 5 V
da Jetson (medir; > 0,5 A usar 1 trecho). Regulamento: as seções que citamos (§3.2.2–§3.2.4) não falam de
iluminação no robô; a luz fica dentro da envolvente. **Confirmar na inspeção** se houver dúvida.
**Consequências:** custo ~R$ 15–25 (fita + IRLZ44N, ESTIMATIVA); ~2 h de montagem. Os pinos 15–20 do J41 ficam todos
ocupados (livres: 31 e 33).

### D-034 — Placa de interface furo a furo; fusível e placa da ESP32 ficam de fora; passa-fios dos motores para a frente
*27/11/2026 · aceita*
**Contexto:** a equipe pediu uma placa única (até 10 × 10 cm), se possível com o fusível, encaixada no chassi como a
placa da ESP32. Ao refazer o andar 3 apareceu um defeito que as verificações não pegavam: o passa-fio do motor
direito (x 16–24, y −49…−41) ficava **embaixo** da placa de desligar, e o cabo atravessava a placa. A verificação de
cabos só olhava MDF e rodas.
**Decisão:**
* Uma placa de interface de **16 × 7 furos (40 × 18 mm)** com tudo que é sinal do J41: botão, LED vermelho, LED
  amarelo, saída da luz. Desenho furo a furo gerado e verificado por `hardware/placa_desligar/layout.py` (redes,
  furos, corpos, parafusos, pontes, bordas; 10 testes negativos). O chassi lê a posição da placa, dos furos e das
  peças do `layout.json`.
* **J1 na borda da frente** (de frente para o passa-fio do J41), **J2 na borda de dentro** (cabo da luz para o
  mastro), botão e LEDs por cima.
* **MOSFET da luz num módulo junto da luz**: a placa fica sem o TO-220 e só o módulo depende da luz comprada.
* **Fusível fica na placa dele**, logo depois da bateria. O fusível protege o fio que sai dela; no andar 3 sobrariam
  ~15 cm sem proteção ao lado da Jetson, e 12 V / 7 A ficariam a um furo dos 3,3 V do J41.
* **Placa da ESP32 não é refeita antes da competição.** É a placa dos motores, e refazê-la a 3 dias do congelamento
  arrisca o carro inteiro. As funções novas são da Jetson. Integração fica para a v0.9, depois de 05/12.
* **Botão com trava de 6 pinos não é usado.** Desligar pede pulso; com trava o botão fica preso. Na bateria a corrente
  passa do que esses botões aguentam. Usar a táctil 6 × 6 e a KCD1.
* Passa-fios dos motores no andar 3 vão para **(53,5; ±30)**, na frente da placa da ESP32, onde ficam os conectores
  dos motores. Nova verificação: **cabo não atravessa placa de circuito**, com teste negativo. Ela achou mais 3 rotas
  que cortavam a borda da placa da ESP32 (VM esquerdo, VBAT) e a placa de interface (chicote do J41); corrigidas: o
  cabo sobe antes de passar por cima. O VBAT passa pelo passa-fio do VM esquerdo (sem trecho solto > 110 mm).
**Consequências:** fios do VM já soldados precisam de **≥ 216 / 156 mm** (antes 210 / 150); cabo dos motores
~139–141 mm de corte (tem 150). 51 verificações + 31 testes negativos no chassi; 10 na placa.

### D-035 — Painel do operador: largada e desligar juntos; placa da ESP32 continua 8 × 8
*27/11/2026 · em parte desfeita no mesmo dia: a equipe já tem um botão de largada soldado no J14; o S3 saiu do painel.
Continua valendo: placa da ESP32 v0.8 sem mudança*
**Contexto:** a equipe prefere botão no lugar do jumper de largada (J14) e uma placa só, do tamanho da anterior
(8 × 8), se possível com o fusível. Todas as peças da placa da ESP32 estão em barra de pinos (trocar é fácil).
**Decisão:** a placa da ESP32 v0.8 fica como está (8 × 8). A placa de interface vira o **painel do operador**
(17 × 7 furos, 43 × 18 mm), ao lado dela no andar 3: botão de **LARGADA** (S3, ligado ao J14 por 2 fios, isolado do
resto), botão de **DESLIGAR**, LED vermelho e LED amarelo, todos por cima, do lado direito. A placa de distribuição
(cobre dividido + fusível) fica no andar 2.
**Por quê:** a v0.8 não tem área livre para o circuito do J41 (pedaços de ~12 × 8 mm entre as trilhas); pôr tudo
nela exigiria aumentar a placa para o lado e mudar de novo os passa-fios do VM e do J41. O painel ocupa uma faixa
que já estava livre e não aumenta o chassi. Os 3,3 V da Jetson ficam fora da placa que tem o VM dos motores.
**Consequências:** 11 testes negativos no desenho do painel; o acesso ao botão de largada no chassi passou para o
painel; novo cabo `largada_j14` (2 Dupont de 10 cm). Uma v0.9 integrada pode ser estudada depois de 05/12.

### D-036 — Placa de distribuição corroída: bateria → fusível → chave → conversores em estrela
*27/11/2026 · aceita*
**Contexto:** a placa do fusível era improvisada (cobre dividido em + e −, fusível e fios soldados). No modelo, o
XL4016 #2 pegava energia no borne do #1, e o VBAT era emendado no terminal da chave.
**Decisão:** placa corroída de face simples, 32 × 44 mm (`hardware/placa_distribuicao/placa.py`, gerada e verificada
pelo KiCad). Tem 4 ilhas: BAT+ e FUS+ separadas pelo fusível 5 × 20 de 7 A; SW+ alimentada pelo fio que volta da
chave; GND. Saídas: um par para cada XL4016 (em estrela), VBAT, LED verde "chave ligada" e D1 1N5408 em paralelo
(catodo no SW+) como proteção contra bateria invertida (queima o fusível; sem perda no uso normal). Cobre de 3 mm ou
mais em todo caminho de corrente, pinos ligados direto. Andar 2, em espaçadores de 10 mm, com um passa-fio novo para
os pares dos XL4016.
**Por quê:** a corrente dos motores deixa de passar pelo borne e pelo fio do XL4016 da Jetson. Cada emenda vira um furo
com solda. O LED evita esquecer a chave ligada e descarregar a LiPo.
**Por que corroída, e o painel do J41 em placa perfurada:** aqui passam até 7 A, e placa perfurada não tem cobre para
isso. No painel passam miliampères, e o desenho furo a furo já é verificado.
**Consequências:** chassi com +7 g (664 g), CG 50,1 mm, tomba com 0,78 g. Cabos `chave_xl` e `jumper_in_xl` saem;
entram `chave_placa`, `alim_xl1` (151 mm) e `alim_xl2` (145 mm). DRC limpo e 7 testes negativos na placa.

### D-037 — Chassi a cortar: v4, com luz na câmera e furos de fixação feitos à mão
*27/11/2026 · aceita*
**Contexto:** a equipe pediu para escolher o chassi a usar, quer furar à mão os furos ("fica mais certinho") e comprou
a fita COB 5 V branco frio para a luz.
**Decisão:**
* **Cortar o v4.** É o único com lugar para tudo o que existe hoje e passa nas 51 verificações. O v1 (placa da ESP32
  v0.7) e o v3 (240 mm) ficam só como referência.
* **Furos de fixação das peças compradas: o laser grava (círculo + cruz), a equipe fura.** São Jetson, ESP32, XL4016,
  placas de interface e de distribuição, câmera, esfera e suportes dos motores. Furando com a peça na mão, uma medida
  estimada errada não estraga a chapa. Continuam **cortados** os furos que alinham duas chapas (porca presa, pivô e
  arco da câmera, pino da bateria): furados à mão em duas peças separadas, quase nunca alinham. Também continuam
  cortados os encaixes, passa-fios e recortes, que não dá para fazer com broca. Os gabaritos do pente continuam
  cortados e servem de guia para a broca. A auditoria do DXF confere que nenhum furo de peça comprada foi cortado
  (teste negativo novo).
* **Luz: placa da luz acima do pivô da câmera, no mesmo plano da placa da câmera.** As orelhas da câmera crescem para
  cima. A fita aponta para onde a câmera olha e acompanha o ângulo (25–65°). O módulo da luz (IRLZ44N) fica atrás e
  o cabo sobe por trás da câmera, preso na travessa do mastro. Embaixo da câmera não cabe: a placa bateria no andar 3
  ao girar.
**Custo:** com a câmera em 65°, a placa da luz avança e o carro passa de 162 para **176 mm** de comprimento e de 160
para **181 mm** de altura (em 45°: 162 mm). Continua longe dos 250 × 150 mm. A altura não aparece nas medidas do
§3.2.2 que temos (comprimento e largura); **confirmar na inspeção**. +3 g; tomba com 0,77 g (limite de software
0,65 g).
**Pendente:** largura da fita e distância entre as marcas de corte. A placa da luz tem 28 × 18 mm, o que dá 2
pedaços de até ~26 mm, ou 1 se a fita tiver mais de 9 mm de largura.

### D-038 — Fim da linha: seguir reto e frear (parar dentro do box); cruzamento sem faixa válida: reto
*27/11/2026 · aceita*
**Contexto:** o robô parava por "linha perdida" quando a linha sumia da faixa mais próxima da imagem. A câmera fica
~14 cm à frente do eixo, a ~12,5 cm de altura, a 45° (chassi do STEP da equipe, 27/11): ela perde o fim da linha
uns 15–20 cm (ESTIMATIVA) antes de as rodas chegarem nele. Depois girava 1 s no lugar e parava com a roda solta
(o `$S` desarma e o DRV8833 dorme). Resultado provável: parar **antes** do box, ou girando. Num cruzamento em que
nenhuma faixa fica válida por um quadro, o robô também começava a girar. O regulamento conta "paradas inesperadas"
como erro (§4.8) e exige parar sozinho no box (§3.2.4).
**Decisão:** se a linha some com o robô indo reto (último `|erro|` e `|erro_longe|` ≤ `reto_max_erro`) ou com
cruzamento detectado, estado AVANCANDO: reto a no máximo `v_avanco` por até `avanco_s`. Linha voltou → SEGUINDO;
não voltou → PARADO "fim da linha". Na curva, BUSCANDO como antes. Ao parar, a Jetson segura motores em zero com a
ESP32 armada (freio) por `parada.freio_s` e só então desarma.
**Por que por tempo e não pelos encoders:** o encoder esquerdo deu 0 em todas as 28 corridas de 22/11 (logs do cartão);
o tempo funciona já. Quando os encoders forem validados (T06/T07), dá para trocar por distância.
**Consequências:** `avanco_s` precisa ser ajustado com a geometria real do box (treino de 04/12; ver o roteiro de
testes). Uma perda de linha numa reta no meio da pista agora termina em parada depois de `avanco_s`, em vez de girar;
`avanco_s` = 0 volta ao comportamento antigo. Sem mudança no protocolo nem no firmware.

### D-039 — Desligar a Jetson pelo botão de largada (segurar 3 s) e LED da ESP32 "pode desligar a chave"
*27/11/2026 · aceita* (a D-028, botão no J41, fica como opção não montada)
**Contexto:** a equipe desligava cortando a energia: os 9 boots de novembro terminaram assim (logs do cartão). Foram
avaliados: (a) botão no J41 + serviço próprio + LED pelo GPIO (D-028); (b) segurar o botão de largada 3 s com o robô
parado: a ESP32 liga a flag DESLIGAR (protocolo v2) e o `seguir_linha.py` chama o `shutdown`; (c) o botão de power do
header da Jetson (pinagem do B01 não confirmada, sem indicador). **A equipe escolheu a (b)**: nenhum hardware novo
(o botão já existe no J14) e a placa única fica só no lado da ESP32.
**O que faltava na (b) e foi feito:**
* **Sinal de "pode desligar a chave":** a ESP32 acompanha a sequência sem mudar o protocolo: depois do pedido, quando a
  Jetson para de mandar comandos (SEM_JETSON), conta `ESPERA_DESLIGAR_MS` (25 s) e passa a dar **2 piscadas por
  segundo**. Antes disso pisca muito rápido (não cortar). Se os comandos voltarem (o serviço reiniciou o programa, o
  shutdown falhou), cancela; se a Jetson não parar de mandar em 8 s, cancela. Se a ESP32 apagar junto (alimentada pelo
  USB da Jetson), LED apagado também quer dizer "pode".
* **Regra do sudo** sem senha (só `/sbin/shutdown -h now`) no `make preparar-jetson`, não só no `make servico`; o
  programa avisa ao abrir se ela faltar.
* O serviço do botão do J41 só é instalado com `instalar.sh --botao-j41`: sem a placa, o pino 18 fica solto.
**Limites (aceitos):** só funciona com o programa do robô rodando (na prova, o `robocar.service`, que reinicia se o
programa cair); pelo SSH, usar `sudo shutdown -h now`. A espera de 25 s é estimativa: medir no T15.
**Motores durante o desligamento:** o pedido só é aceito com o robô parado; quando a Jetson some, o watchdog desarma
em 1 s e os drivers dormem (nSLEEP baixo; com a ESP32 sem energia, os pull-downs de 10 k fazem o mesmo).

### D-040 — Placa única: placa da ESP32 + placa de distribuição numa só; fita de LED no USB da Jetson
*28/11/2026 · aceita* (revê a D-034/D-035 na parte "não refazer a placa da ESP32 antes da prova"; o circuito de
energia da D-036 vira o bloco B1)
**Contexto:** hoje há duas placas de cobre (a da ESP32 v0.8 e a do fusível). A equipe quer uma só, desenhada por outras
pessoas. A Jetson e a ESP32 continuam separadas. O desligamento é pelo botão de largada (D-039), sem nada no J41.
**Decisão:** os requisitos estão em [10_placa_unica.md](10_placa_unica.md):
* blocos: energia (fusível 7 A logo depois da bateria, chave por fios, saídas em estrela para os 2 XL4016, VBAT, LED
  "chave ligada", diodo de proteção), 2 DRV8833 com 470 µF e pull-down do nSLEEP, ESP32 em barra fêmea só pelo USB,
  encoders em 3,3 V, botão de largada/desligar táctil na placa, LED de estado grande no GPIO2;
* **pinagem igual à do `config.h`**: o firmware não muda e a v0.8 fica de reserva;
* **fita de LED no USB da Jetson** (5 V regulado, acende com ela): na placa só um lugar reservado e não montado
  (MOSFET no GPIO13);
* trilhas: ≥ 3 mm (recomendado 4 mm, estanhado) no caminho do fusível; 1,5 mm nos motores; 1,0 mm nos sinais.
**Consequências:** prazo de montagem e teste até 02/12 (§4.9 do regulamento); se não ficar pronta, corre com a v0.8 + placa
do fusível. A placa da interface do J41 (D-033/D-035) não é necessária.

### D-041 — Bateria: a Jetson desliga sozinha quando a ESP32 corta os motores por bateria baixa
*28/11/2026 · aceita*
**Contexto:** a ESP32 já media a bateria (divisor 220k/47k), avisava abaixo de 9,9 V (3,3 V/célula) e, abaixo de
9,6 V (3,2 V/célula) por 2 s, entrava em FALHA_BATERIA e cortava os motores. Mas a Jetson continuava ligada,
puxando ~1 A: a LiPo seguiria descendo abaixo de 9 V (3,0 V/célula), o que a estraga. E nos testes sem a ESP32 no
programa (`make visao`, `calibrar`) ninguém olhava a bateria.
**Decisão:** com FALHA_BATERIA por `bateria.desligar_jetson_s` (30 s), o `seguir_linha.py` desliga a Jetson (mesmo
caminho do botão, regra do sudo). A tela mostra a bateria em V e % estimada (tabela de LiPo em repouso; com os
motores puxando a % mente para baixo) e avisa uma vez quando passa de 9,9 V. Novo `make bateria`: lê a bateria pela
ESP32 sem mandar nenhum comando. Sem mudança no firmware nem no protocolo.
**Limites:** só protege com o programa do robô rodando (`make carro` ou o serviço); nos testes de câmera, rodar
`make bateria` de vez em quando ou usar a fonte de bancada. Depois que a Jetson desliga, a chave tem de ser desligada:
os XL4016, o LED da placa de distribuição e o divisor ainda puxam alguns mA. A leitura do ADC da ESP32 tem erro de
alguns %: conferir uma vez com o multímetro (comparar com o `make bateria`).

### D-042 — Limiar local, roda de dentro sem ré e velocidade menor (falha da pista de 28/11)
*29/11/2026 · aceita*
**Contexto:** na sessão de 5 voltas de 28/11 à noite o robô girava no próprio eixo e se perdia logo depois da
largada (vídeos e `20261128_210340.csv`). As máscaras das fotos mostraram a causa: com o limiar único da imagem, os
**cantos de baixo** (a lente grande-angular escurece as bordas) e as **sombras** (mão, robô, pessoas) viravam "linha".
Quando a linha de verdade saía do centro, o detector pegava o canto (erro ±0,95) e o controle mandava virar com
força: com a correção maior que a velocidade, **a roda de dentro dava ré** e o robô girava no lugar.
**Decisão:**
* `visao.limiar_modo` = **"local"** (padrão e `config.json`): cada pixel comparado com o chão ao redor (mediana numa
  janela de ~41 px, feita na imagem reduzida 4×; 0,3 ms no PC). Escuro = abaixo de razão × chão ao redor (razão da
  calibração, no máximo 0,68). Nas fotos reais a fração "escura" caiu de 12–69 % para 5–6 % (só a linha) e dois
  quadros em que o modo antigo perdia a linha passaram a achá-la.
* `controle.giro_max_frac` = 1,0: |correção| ≤ velocidade, a roda de dentro no máximo para.
* Mais devagar e mais suave: `v_max` 0,35 → 0,22, `v_min` 0,2 → 0,15, `v_avanco` 0,25 → 0,18, `v_busca` 0,40,
  `kp` 0,6 → 0,45, `k_frente` 0,3 → 0,2. `avanco_s` 0,9 s (estimativa para ~30 cm a 0,18; medir a velocidade).
**Limite:** no modo local uma **marca grande pintada** (box preenchido) não fica "escura" (vira o próprio fundo); a
parada é por "fim da linha". Para usar `parada.usar_marca`, voltar ao modo "adaptativo".
**Revisão (29/11, medidas no chão):** o motor tem **zona morta**: a 0,18 o robô não sai do lugar, a 0,25 anda 35 cm em
2 s (**17,5 cm/s**; 0,30 → ~24 cm/s). Com `v_max` 0,22 o robô armou e não andou. Velocidades passam para `v_min` 0,25,
`v_max` 0,30, `v_avanco` 0,25 e `avanco_s` = 0,306 m / 0,175 m/s ≈ **1,75 s**. A janela do limiar local passa de 41
para **81 px**: perto da câmera a linha tem ~27 px e, com 41, o trecho de baixo sumia da máscara.

### D-043 — Compensar a zona morta do motor; cruzamento perto da largada (28/11, noite)
*29/11/2026 · aceita*
**Contexto:** com velocidades acima da zona morta (D-042, revisão), o robô "se esforçava" para arrancar e, em
qualquer correção, a roda de dentro caía abaixo de ~0,2 de PWM e **travava**: ele virava de uma vez, passava da linha
e se perdia. No X a poucos centímetros da largada, a faixa de cima pegou o braço do X; e a largura de referência da
linha, "viciada" por mãos e sombras durante a espera da largada, fez a linha normal parecer "larga" (cruzamento).
**Decisão:**
* `controle.zona_morta` = 0,18: o comando de cada roda vira PWM = 0,18 + 0,82 × |w| (0 continua 0 = freio). As
  velocidades passam a ser **acima da zona morta**: `v_max` 0,15 (PWM 0,30, ~24 cm/s), `v_min` 0,10 (PWM 0,26, ~18 cm/s),
  `v_avanco` 0,10, `v_busca` 0,27 (PWM 0,40), `avanco_s` 1,65 s; `kp` 0,30, `k_frente` 0,10.
* Visão: faixas além de uma faixa "larga" (cruzamento/X) não contam (`ignorar_acima_cruzamento`); a largura de
  referência tem piso de 4 % da largura da imagem (`largura_ref_min_frac`). Sem o piso, o teste novo reproduz o caso
  (linha normal vira cruzamento, 0 faixas válidas).
**Consequências:** o `make movimento` continua em PWM direto (sem compensação). 5 testes novos.

### D-044 — Roda de dentro nunca a zero (freio), integral e trim para motor mais fraco
*29/11/2026 · aceita*
**Contexto:** com a D-043, em 3 de 5 voltas o robô começou seguindo e saiu para a **esquerda** (`20261128_220817.csv`,
vídeos). Na volta 2, com as rodas quase iguais (E 0,16, D 0,14 — até puxando para a direita), a linha foi do centro a
+0,30 em menos de 0,5 s: **o motor esquerdo rende menos**. (O encoder esquerdo também nunca contou: conferir cabo e
conector do motor esquerdo.) Ao corrigir, a roda de dentro recebia exatamente 0, que na ESP32 armada é **freio**: o
robô girava com ela travada e passava da linha.
**Decisão:** `giro_max_frac` 1,0 → **0,7** (a roda de dentro fica em ≥ 30 % de v, nunca zero); termo **integral**
(`ki` 0,3, limitado a `i_max` 0,15) que compensa sozinho um lado mais fraco; **`trim`** (> 0 = mais força na roda
esquerda) aplicado ao PWM no `seguir_linha.py` e no `make movimento` (`--trim`), para calibrar no teste de reta.

### D-045 — O robô virava para o lado contrário do comando; rejunte e linha "achada" em uma faixa só
*29/11/2026 · aceita (teste 5a confirmou: lados trocados; `trocar_motores` true no `config.json`)*
**Contexto:** em 4 das 5 voltas de 28/11 (`20261128_220820.csv`) o erro cresceu sem parar **enquanto** o controle
mandava virar para o lado da linha (ex.: erro +0,02 → +0,99 em 1 s com E 0,20 e D 0,00, que deveria virar para a
direita). No vídeo da 1ª volta o comando era virar para a **esquerda** (E 0, D 0,20) e o robô girou para a **direita**.
Sinal certo no código (erro > 0 = linha à direita = roda esquerda mais rápida); o retorno físico é invertido, como se
os motores estivessem nos conectores trocados. Bate com: (a) T05 (21/11), em que as duas rodas giravam ao contrário e
os dois `INVERTER_*` foram trocados; (b) `trim` 0,08 ("mais força na esquerda") fez o robô puxar **mais** para a
esquerda; (c) só o encoder do canal "esquerdo" nunca conta. O usuário conferiu a placa com o multímetro (28/11):
todos os fios com continuidade. Depois de perder a linha, o robô também "achava" a linha em pedaços de sombra ou no
canto da imagem, numa faixa só (erro ±0,99), e virava atrás deles.
**Decisão:** sem mudar pinagem nem protocolo:
* `esp32.trocar_motores` (padrão **false**): a Jetson troca esquerda e direita nos comandos e nos encoders
  (`LinkESP32(trocar_lados=...)`). A equipe liga depois de confirmar com `make movimento OPCOES="--armar --lados"`
  (só a roda esquerda, só a direita, giro para a direita). Alternativa definitiva: trocar os cabos na placa.
* Visão: trecho com espessura média (pixels escuros por linha da faixa) < `largura_min_rel` (0,4) × largura típica
  da linha não é candidato: rejunte, veio e risco de até ~4 px saem; a fita tem 18–27 px.
* Controle: com a linha perdida (BUSCANDO/AVANCANDO), só volta a seguir com a linha em ≥ `readquirir_faixas` (2)
  faixas por ≥ `readquirir_quadros` (2) quadros seguidos. Seguindo, uma faixa continua bastando.
* Testado e descartado: abertura de 5 px (apagava a fita longe e quase deitada, ~6 px de altura) e "chão ao redor"
  por fechamento morfológico (pegava sombras largas que a mediana ignora).
**Consequências:** nas 150 + 68 fotos de 28/11, as detecções de uma faixa só em sombra/canto somem; nas fotos com a
linha, ela continua achada (3–4 faixas). 8 testes novos. Se o teste 5a mostrar os lados certos, a causa é outra:
mandar o diagnóstico antes de mexer em ganhos.
**Confirmação (29/11):** `make movimento` com as rodas no ar: no GIRO (comando esquerda +, direita −) a roda direita
física foi para a frente e a esquerda para trás, e o encoder lido no canal "direito" contou para trás (−8701), ou
seja, está na roda esquerda física. No teste `--lados`, "SO a roda ESQUERDA" girou a direita e vice-versa.
`trocar_motores` = true no `config.json` da equipe. Consequência: o encoder que **nunca conta** é o da roda
**direita** física (canal "esquerdo" da ESP32, J12). **Na placa única** ([10_placa_unica.md](10_placa_unica.md)),
ligar cada motor no lado certo e voltar `trocar_motores` para false — conferir de novo com `--lados`.

### D-046 — Força para virar na curva, giro de busca mais forte e marca antes da curva
*29/11/2026 · aceita*
**Contexto:** primeira pista com os lados certos (D-045) e `v_max` 0,40: o robô seguiu a reta, a 1ª curva e o X, mas
parou na **2ª curva** em 3 de 3 voltas (`20261129_174559.csv`, vídeos). Três causas nos logs:
1. Ao ver a curva, `v` cai para `v_min` (0,10) e a correção ficava limitada a `giro_max_frac` × v = **0,07**: rodas
   E 0,03 / D 0,17 por até 0,6 s, com o erro parado em ~0,7. Sem força para virar, a linha saía da imagem.
2. No giro de busca para a **esquerda** (`v_busca` 0,27 = PWM 0,40) o encoder da roda esquerda **parou** e o robô
   quase não girou (vídeo); para a direita girou e achou a linha em 0,3 s.
3. Numa volta, a marca "|" logo antes da 2ª curva virou "cruzamento" e o robô seguiu reto (`erro_longe` −0,72).
**Decisão:**
* Sai `giro_max_frac`; entram `giro_max` (0,35, limite de |u|) e `roda_dentro_min` (0,02): a roda de dentro nunca
  fica abaixo disso (nem ré, nem 0 = freio) e o que faltar vai para a de fora, mantendo a diferença 2u.
* `v_busca` 0,27 → **0,40** (PWM 0,51); `tempo_busca_s` 1,0 → 1,5 s.
* Linha perdida num cruzamento só segue reto se `|erro|` e `|erro_longe|` ≤ `reto_max_erro_cruzamento` (0,5);
  acima disso era curva: BUSCANDO para o lado dela.
* `config.json`: `k_frente` 0,1 → **0,2** (começa a virar antes, a 0,40 a curva chega rápido).
**Consequências:** 2 testes novos (123). Se ele passar a "serpentear" na reta, baixar `k_frente` ou `kp`; se ainda
sair na curva, baixar `v_max` ou subir `severidade` (frear antes).

### D-047 — Reconhecer a entrada do box e parar pela distância do encoder
*29/11/2026 · aceita (distância de parada a calibrar)*
**Contexto:** com a D-046, 3 de 3 voltas completas até o box (`20261129_180059.csv`, vídeos), mas o robô **passou
reto e bateu na parede**. O box da pista de testes é um contorno de fita no fim da linha. Ao chegar, a câmera via o
contorno: a borda de entrada virava "cruzamento" (AVANCANDO) e, logo depois, a **lateral direita do box virava "a
linha"** (SEGUINDO, erro +0,67): o robô seguia a lateral, saía pelo canto e seguia reto 1,65 s até a parede. Além
disso, a `v_avanco` 0,10 o encoder mostrou ~7,5 cm/s (não os ~18 estimados): parar por tempo não é confiável.
**Decisão:**
* Visão (`det["box"]`): a linha termina numa borda perpendicular, vista na faixa 0 ou 1 (`box_faixa_max`), que sai
  ≥ `box_lados_rel` (1,5) × largura da linha **para os dois lados**, e **nada estreito continua** acima do miolo da
  borda (cruzamento, X e marca "|" continuam; as laterais do box sobem perto das pontas). Um trecho largo da faixa
  seguinte encostado na borda entra nela (borda inclinada). Nas 374 fotos de 28–29/11: as 3 entradas de box
  reconhecidas, nenhum X, marca ou curva.
* Controle: box em `box_quadros` (2) quadros seguidos, depois de `box_tempo_minimo_s` (2 s) da largada → AVANCANDO
  **sem voltar a seguir linha** e parada após `box_cm` (36 cm, **a calibrar**) pelo encoder (motivo "box").
  "Fim da linha" também passa a parar pela distância (`avanco_cm` 31). Sem encoder, por tempo (`avanco_s`); com
  encoder, `avanco_max_s` (8 s) de segurança.
* `controle.Odometro`: distância desde a largada pelo encoder que **mais** contou (o direito não conta),
  `pulsos_por_cm` 36. O log ganha as colunas `box` e `dist_cm`; a tela mostra a distância ao parar.
* Visão: a largura de referência só aprende com a linha seguida (antes, o que ficava além de um cruzamento também
  ensinava).
**Consequências:** 11 testes novos (134). Se o box oficial for só o fim da linha (sem contorno), o "fim da linha"
continua valendo.

### D-048 — Destravar na largada e ajuste da parada no box
*29/11/2026 · aceita*
**Contexto:** com a D-047, **3 de 3 voltas pararam no box** (`20261129_181437.csv`, "BOX: RETO" nas 3), a
36,1–36,7 cm do reconhecimento da entrada. Na 1ª, a traseira ficou ~1 cm em cima da borda de entrada; nas outras
duas, "perfeito". Mas nas voltas 2 e 3 o robô **não saiu do lugar** por 8 s (comando ~0,38 = PWM ~0,49 nas duas
rodas; encoder parado) até um empurrão; na 3ª, girando com a roda de fora a 0,46 também ficou parado. Na 1ª saiu na
hora. Atrito de partida (esfera no piso/rejunte), não comando.
**Decisão:**
* **Destravar** (`controle.destravar_*`): com as rodas comandadas e o encoder parado por 0,5 s, soma força aos
  poucos (0,6 por s, até +0,3) a cada roda comandada, até o encoder andar 0,5 cm; aí tira. Sem resposta por mais
  1 s com a força máxima, desiste até a próxima largada e avisa (encoder solto não pode virar "força extra" eterna).
  Vale seguindo, avançando e no giro de busca. Log: coluna `destravar`.
* `controle.Odometro` passa a somar o |movimento| de cada encoder (cresce sempre, também girando no lugar).
* `box_cm` 36 → **37,5** (traseira em cima da borda numa volta; margem do box de 27 cm com o chassi de 24,6 cm:
  2,4 cm no total).
**Consequências:** 3 testes novos (137).

### D-049 — Box falso, fotos que acabavam antes das voltas e travas na pista nova
*30/11/2026 · aceita*
**Contexto:** 4 voltas numa pista nova (formato não informado de propósito, para não enviesar; `20261130_174446.csv`).
1. **Sem fotos das voltas:** a sessão ficou minutos esperando a largada e as fotos periódicas (0,5 s) encheram o
   limite de 400 antes da 1ª volta.
2. **2 "boxes" falsos** (a 394 cm e a 25 cm da largada): depois de "entrar", a linha continuou **no centro** por 174 e
   268 quadros (|erro| ≤ 0,3, ≥ 3 faixas). Nos 3 boxes de verdade de 29/11: **0** quadros assim.
3. **Travas:** na largada da volta 1, ~5 s parado com o comando E 0,23 / D 0,44 e, com o destravar, até E 0,56 / D 0,74
   (PWM ~0,6–0,8): o encoder quase não andou e a bateria quase não caiu (12,33 → 12,32 V), como se os motores **não
   puxassem corrente**. Depois saiu sozinho com menos força. Na volta 2, avançando a 0,10 ele se arrastou a ~4 cm/s
   (parou por tempo, 8 s). O giro de busca para a esquerda andou 2,5 cm em 1,5 s. O destravar desistiu na largada
   e ficou desligado o resto da volta.
**Decisão:**
* Fotos: periódicas só com o robô andando; limites separados para periódicas e eventos (1500 cada). O
  `make diagnostico` leva os 200 eventos e as 150 periódicas mais recentes.
* Box: a borda precisa ter ≥ `box_largura_min_frac` (0,45) da largura da imagem (as 3 de 29/11: 0,67–0,77). Depois
  de entrar, linha no centro (`box_cancelar_*`: |erro| ≤ 0,3, ≥ 3 faixas, 3 quadros) **cancela** o box e volta a seguir
  (`>>> BOX FALSO` na tela).
* Destravar: depois de desistir, volta a valer quando o encoder anda de novo (antes: só na próxima largada).
* `v_avanco` 0,10 → **0,15** (PWM 0,30).
* **Hardware a conferir** (não é código): motor que não puxa corrente com PWM alto parado aponta para o trilho dos
  motores (limite de corrente do XL4016 #2 baixo demais, tensão caindo na partida) ou para a proteção de sobrecorrente
  do DRV8833. Medir a tensão dos motores com o robô travado.
**Consequências:** 7 testes novos (141).

### D-050 — Calibrar as distâncias a partir do eixo (chassi novo)
*03/12/2026 · aceita*
**Contexto:** a equipe trocou o chassi. A distância cega (19,9 cm, medida à mão em 28/11 com o `make fotos`), a
distância em que a entrada do box é reconhecida e a posição do eixo em relação à traseira mudam, e com elas
`avanco_cm` e `box_cm`.
**Decisão:** `make distancias` (`calibrar_distancias.py` + `robocar/distancias.py`), sem motores: uma fita
atravessada em 4–6 distâncias medidas do eixo; o centro dela (no meio da imagem, porque a lente curva a fita) é
achado por Otsu (o limiar local erra perto da borda de baixo) e o modelo do chão plano em perspectiva
`d = a + b/(y − c)` dá a distância de qualquer linha da imagem: borda de baixo (distância cega), faixas, entrada do
box (topo da faixa `box_faixa_max`). Com o comprimento do robô, a traseira e o box, sugere `avanco_cm` e `box_cm`
para o robô ficar **centrado** no box. Para cada posição, mostra também se a visão já chamaria a fita de entrada
do box. Roteiro: seção "Chassi novo" (lados, calibração, distâncias, pulsos por cm, pista).
**Consequências:** 11 testes novos (152). As sugestões são o ponto de partida; a parada final ainda se acerta na
pista (a frenagem depois do comando acrescenta alguns cm).

### D-051 — Distâncias do chassi novo
*03/12/2026 · aceita (box_cm a confirmar na pista)*
**Contexto:** chassi novo, menor. A equipe preferiu medir a distância cega à mão, como em 28/11 (`make visao`, tira
atravessada puxada até sumir pela borda de baixo): **~14,3 cm** do eixo (era 19,9). Robô de **16,5 cm** (era 24,6),
eixo a **5,5 cm** da traseira (era 9,5); box de 27 cm.
**Decisão** (`config.json`):
* Folga no box: (27 − 16,5) / 2 = **5,25 cm** de cada lado; eixo centrado a 5,25 + 5,5 = **10,75 cm** da borda de entrada.
* `avanco_cm` = 14,3 + 10,75 ≈ **25,0** (linha que só acaba).
* `box_cm` ≈ **31,0** (estimativa): no chassi antigo o box era reconhecido e a frenagem somava ~6,9 cm além da
  distância cega (37,5 − 10,7 − 19,9); com a câmera mais perto do chão esse trecho encolhe (5,0 cm se proporcional
  à distância cega, 6,9 se igual): 14,3 + 5–7 + 10,75 = 30–32. A folga de 5 cm de cada lado cobre o erro; acertar com
  3 voltas medindo traseira e frente.
**Largura** (informada depois): **13,5 cm**. No box de 17 cm de largura sobram só **1,75 cm de cada lado**: a parada
precisa sair centrada e reta (centrado, cabe até ~13° torto; 1 cm deslocado, só ~4°). O trecho final é reto e sem
olhar a linha (`box_cm`), então o rumo na hora de reconhecer o box decide o lado: medir as sobras laterais na pista.
**Consequências:** a câmera enxerga mais perto do robô: menos antecipação nas curvas a 0,40 (observar na pista).
Rodas mais próximas (robô mais estreito) viram mais rápido com a mesma diferença entre elas: se ele "serpentear",
baixar `kp`/`k_frente`.

### D-052 — Não frear até parar na curva; fim de curva fechada não é cruzamento
*03/12/2026 · aceita*
**Contexto:** chassi novo, pista de lona/papel branco sobre piso escuro (`20261203_163502.csv`, fotos). (1) Entrando
numa curva, a velocidade caía até `v_min` 0,10 e a roda de dentro ia a 0,02 (PWM 0,26 e 0,20): o robô **parou**
(encoder e imagem congelados) e não saiu mais, nem com o destravar somando +0,3 (rodas a E 0,35 / D 0,52) — só com
ajuda, depois de ~6 s. (2) No fim de uma curva fechada para a esquerda, a linha ficou deitada e visível numa faixa
só: virou "cruzamento" com o último erro em −0,43 (≤ 0,5) e ele **seguiu reto para fora da pista**, embora o erro
longe estivesse em −0,7 havia meio segundo.
**Decisão:**
* `v_min` 0,10 → **0,22** (PWM 0,36; também no `config.json`) e `roda_dentro_min` 0,02 → **0,10**: na curva as duas
  rodas continuam rodando para a frente; parado, o atrito de partida não é vencido.
* Destravar mais rápido e mais forte: depois de 0,3 s parado, +1,5 por s até **+0,5**; desiste depois de 1,5 s.
* Cruzamento só segue reto se o **pior** |erro|/|erro_longe| dos últimos 8 quadros (`reto_historico_quadros`) ≤ 0,5.
  Nos cruzamentos de verdade de 29/11: no máximo 0,40; nas curvas de hoje: 0,66–0,68.
* Nas fotos aparece um **cabo com conector** no canto de baixo à esquerda da imagem: tirar da frente da câmera.
* Continua pendente a medida da tensão dos motores no momento da trava (D-049): rodas a PWM ~0,5–0,6 sem sair do
  lugar é força demais para só atrito.
**Consequências:** 1 teste novo (153). Curvas mais rápidas: se ele passar a sair por fora nas curvas fechadas, baixar
`v_max` antes de baixar `v_min`.

### D-053 — Não cortar caminho por outro trecho da pista; centralizar dentro do box
*03/12/2026 · aceita*
**Contexto:** 3 voltas (`20261203_165130.csv`, fotos). A 1ª completa (510 cm até o box). Na 2ª e na 3ª o robô
**cortou caminho** (270 e 199 cm), atravessando uma parte em branco até outro trecho da pista, e **parou torto no
box**, com a roda direita em cima da lateral. A pista não é descrita de propósito: as regras abaixo valem para
qualquer pista. Nos logs:
1. Seguindo, a linha ia para a borda direita (+0,95) e, num quadro, o rastreador pulou para uma linha a −0,60: a
   faixa de baixo não tinha histórico próprio e aceitava qualquer coisa.
2. Girando para a **direita** atrás da linha, aceitou uma linha que apareceu à **esquerda** (−0,74). Girando no
   lugar, a linha perdida só pode entrar pela borda do lado do giro.
3. Depois de seguir reto num cruzamento, aceitou uma linha longe do centro nas duas faixas (+0,73 perto, +0,93 longe).
4. Dentro do box, o meio entre as laterais foi a −0,18/−0,23 (robô à direita do meio) nas voltas 2 e 3; na 1ª
   ficou entre 0 e −0,12.
**Decisão:**
* Visão: a faixa sem histórico usa a posição da faixa mais perto que tinha a linha como previsão (e o limite de
  salto vale para ela).
* Controle, ao voltar a seguir a linha: girando para um lado, só aceita linha **desse lado** ou com |erro| ≤
  `readquirir_centro` (0,35); depois de seguir reto, só com |erro| ou |erro_longe| ≤ 0,35. Nas voltas boas de
  29/11 e 03/12 nenhuma volta válida seria rejeitada; as rejeitadas em 29/11 eram justamente a lateral do box.
* Box: a visão mede o meio entre a lateral esquerda e a direita (`box_centro`); no trecho final o robô corrige
  para ele (`box_kp` 0,3, no máximo `box_giro_max` 0,08 de cada lado).
**Consequências:** 6 testes novos (159).

### D-054 — X em ângulo, box que piscava e câmera torta
*04/12/2026 · aceita*
**Contexto:** robô de 697 g. Pista nova da equipe (`20261203_204658.csv`, fotos). Volta 2: chegou **torto** ao box; a
entrada piscou (sim, não, sim, não) e nunca deu 2 quadros seguidos, então não entrou no modo box; voltou a seguir a
**lateral** do box (|erro_longe| 0,34, abaixo do limite de 0,35) e saiu da pista. Volta 3: num **X em ângulo**, a
linha e o braço do X se juntaram num trecho só, mais largo que a linha mas não o bastante para ser "cruzamento"; o
centro desse trecho puxou o robô para o braço (o erro perto foi de −0,07 a +0,35 num quadro) e ele seguiu o outro
caminho. A equipe acreditou que "agora ele faz 90° nos cruzamentos" e mudou a pista; o regulamento exige seguir
reto em cruzamentos e interseções com ângulos ≠ 90°, então o X em ângulo precisa continuar nos testes. A câmera
está levemente virada para um lado: o "meio" medido não é o meio do robô (no box ele parava com a roda direita
na lateral).
**Decisão:**
* Visão: trecho entre `fator_fundido` (1,5) e `fator_largo` (2,5) × a largura da linha = linha + braço juntos; a
  linha fica na parte dele mais perto da previsão, e esse trecho não ensina a largura. A previsão de cada faixa
  passa a ser **onde ela estava no quadro anterior** (`prever_pelo_quadro_anterior`); a extrapolação das faixas de
  baixo, entortada pelo X, só vale para faixa sem histórico. Teste novo: X a 35° vindo de longe até passar por baixo
  do robô, erro ≤ 0,12 o tempo todo (antes: 0,37 e seguia o braço).
* Box: entrada vista em `box_quadros` (2) dos últimos `box_janela` (4) quadros. `readquirir_centro` 0,35 → 0,30.
* **`make alinhar`** (`alinhar_camera.py`, sem motores): robô centrado e reto sobre uma fita reta; mede onde a linha
  aparece em cada faixa e grava `config/alinhamento.json` (fora do git, como a calibração). O erro passa a ser medido
  a partir desse "meio" (perto, longe e o meio entre as laterais do box). `--desfazer` apaga.
* Log ganha `box_centro`.
**Consequências:** 6 testes novos (165).

### D-055 — Box chegando torto e faixa presa num braço durante o giro
*04/12/2026 · aceita*
**Contexto:** 4 voltas com a câmera alinhada (`make alinhar`: desvio +0,10 a +0,12; `20261203_210657.csv`, fotos).
Volta 1 ótima, mas parou por "fim da linha", não por box, um pouco à direita: chegou ao box **deslocado e torto**,
a borda de entrada apareceu inclinada e cortada (79 px, menos que os 45 % exigidos) e ele seguiu a lateral direita
(|erro_longe| 0,27). Voltas 2–4 (loop, voltou ao início): numa região com S, X e trechos próximos, **girando** atrás
da linha, a faixa de cima pegou um braço do outro lado da imagem (perto −0,90, longe +0,72) e, com a previsão pelo
quadro anterior (D-054), ficou presa nele.
**Decisão:**
* Box também pelas **laterais**: borda larga perto (faixa 0 ou 1) e, em ≥ 2 faixas acima dela, um par esquerda/direita
  com **nada entre eles** (num X ou cruzamento a linha continua entre os braços). Nas fotos de 28/11 a 03/12, com a
  largura da linha conhecida: as 9 entradas de box reconhecidas (antes, a de 03/12 à noite e a de 04/12 falhavam);
  os outros acertos ficam dentro do box ou no giro de busca, onde o controle não usa o box.
* Girando (BUSCANDO), a visão não usa o quadro anterior (`processar(..., sem_historico=True)`); e uma faixa nunca
  fica longe da continuação das faixas de baixo (se ficar, solta a posição dela).
**Consequências:** 2 testes novos (167).

### D-056 — Junção em 90° com a linha continuando reto; salto menor
*04/12/2026 · aceita*
**Contexto:** 3 voltas (`20261203_211907.csv`, fotos). Voltas 1 e 2: **completas e paradas no box** (box reconhecido
nas duas, a 420 e 431 cm). Entre a 2ª e a 3ª a equipe criou uma curva de 90° na pista; na 3ª ele "fez a curva e voltou
à origem". As fotos mostram que, nesse ponto, a linha **cruza** outra fita e continua reta depois dela (um "+"): pelo
robô é um cruzamento, e ele seguiu reto (regra da prova: reto em cruzamentos e interseções), o que nessa pista leva de
volta ao início. Logo depois do cruzamento, a faixa de baixo pulou 90 px para um pedaço da fita atravessada e o robô
começou a virar para a direita antes de voltar para a linha reta.
**Decisão:** `salto_max_frac` 0,35 → **0,25** (80 px; a 60 fps a linha anda ~10 px por quadro nem nas curvas mais
fortes). O comportamento "reto no cruzamento" fica: uma curva de 90° em que a linha **também continua reto** é um
cruzamento/bifurcação. Qual ramo seguir numa bifurcação continua sem resposta da organização (`preferencia_bifurcacao`
= "reto"): **perguntar no treino de 04/12**. O regulamento prevê curvas de raio ≥ 100 mm, não cantos de 90°.
**Consequências:** sem teste novo (167); as entradas de box das fotos continuam reconhecidas.

### D-057 — Desfaz a D-056 e escolhe a linha certa na largada
*04/12/2026 · aceita*
**Contexto:** 3 voltas com a D-056 (`20261203_213714.csv`, fotos): nas duas primeiras o robô **largou logo antes de um
cruzamento** e deu meia volta; na 3ª, num cruzamento, virou à direita. Na largada, a faixa de baixo só via dois pedaços
da fita atravessada (em arco, pela lente); o robô escolheu o da direita (erro +0,54) e, com o salto menor da D-056
(0,25), recusou a linha de verdade nas faixas de cima (100 px dali). A equipe sentiu o robô "mais burro" nesta versão
e prefere manter "cruzamento = seguir reto".
**Decisão:**
* `salto_max_frac` volta a **0,35** (D-056 desfeita).
* Na largada (até achar a linha em 2+ faixas), a linha é o trecho que **mais sobe pela imagem**, faixa a faixa, com
  passos de no máximo 2 alturas de faixa entre vizinhas; pedaços que não sobem (fita atravessada logo à frente) não
  contam (`exigir_continuacao_sem_historico`). Nas fotos de largada de 03/12: as duas de hoje passam a pegar a linha
  (erro ~0); as das outras sessões não mudam.
* "Cruzamento = seguir reto" continua.
* Versão de referência que deu 2 de 3 voltas completas com box: `a839fb4` (D-055).
**Consequências:** 1 teste novo (168).

### D-058 — Depois do cruzamento, seguir a linha que sobe; linha do tempo das decisões
*04/12/2026 · aceita*
**Contexto:** 3 voltas com a D-057 (`20261203_214826.csv`): largada antes do cruzamento resolvida; voltas 1 e 3 até o
box. Na 3ª, num cruzamento logo depois da largada, ele **virou para o outro caminho** (nas outras seguiu reto). Pela
linha do tempo: ficou ~2 s seguindo reto no cruzamento (quase parado), a visão perdeu o histórico e, ao voltar a ver a
linha, a faixa de baixo pegou o **pedaço curvo da fita atravessada** à direita (perto +0,69) enquanto a de longe via a
linha reta (longe −0,01). Seguindo o perto, virou para a direita, perdeu a linha, girou para a direita e achou o outro
caminho. O mesmo "perto +0,67 / longe +0,04" aparece nas outras voltas, só que ali ele voltou para a linha reta a tempo.
**Decisão:**
* A regra da largada (D-057: a linha é o trecho que mais sobe pela imagem) vale também **sempre que a visão perde o
  histórico seguindo em frente**; no giro de busca, não (ali a linha certa pode estar só embaixo).
* **`make decisoes`** (`linha_do_tempo.py`): para cada volta, cada mudança de estado com tempo, distância, o que a
  câmera via e o motivo (cruzamento, curva, box, box falso, por que parou); marca "perto e longe DISCORDAM" quando
  |perto − longe| > 0,4 (uma faixa pegou outra coisa).
**Consequências:** 3 testes novos (171).

### D-059 — Uma linha não pula de lado entre faixas vizinhas
*04/12/2026 · aceita*
**Contexto:** foto enviada pela equipe (pista dela, volta em que ele "busca a virada à direita" com uma linha reta à
frente): as faixas 1, 2 e 3 viam a linha reta no meio; a reta acabava logo acima da faixa de baixo, que só via os
pedaços da fita curva nos cantos. A faixa de baixo aceitou o pedaço da direita (a 92 px da linha, dentro do salto de
112 px) e o erro "perto" (+0,71) mandou virar, com 3 de 4 faixas mostrando a reta (longe +0,14). A D-058 não pegava
este caso: o robô não tinha perdido o histórico.
**Decisão:** depois de escolher a linha em cada faixa, as faixas aceitas são quebradas onde a linha "pula" mais que
`passo_max_faixas` (2,5) × a altura da faixa para o lado entre vizinhas (~60 px); fica o **maior trecho contínuo**
(empate: o mais embaixo), e o resto vira AUSENTE e esquece a posição. Uma fita mais inclinada que isso já aparece larga
(cruzamento), então uma curva de verdade nunca é quebrada. Na foto da equipe: erro perto +0,71 → +0,14 (igual ao
longe; com o alinhamento da câmera, ~0).
* Ajustes da D-058 achados na conferência com todas as fotos: abaixo da "linha que sobe", só os trechos **largos**
  ficam (como borda de box ou cruzamento, nunca como linha); e a borda do box conta mesmo quando a "linha" escolhida
  na faixa foi outra (chegando sem histórico, a lateral do box era escolhida e a borda sumia). Conferência com
  histórico zerado em todas as fotos de 28/11 a 04/12: as 11 chegadas ao box reconhecidas; as outras marcações ficam
  dentro do box, parado ou no giro (onde o controle ignora); pistas sem box, nenhuma.
**Consequências:** 2 testes novos (173), um deles reproduz a foto (sem a regra: +0,65; com: +0,14).

### D-060 — Volta sem erros; box mais firme no meio; bateria
*04/12/2026 · aceita*
**Contexto:** câmera mais inclinada, `make alinhar` e `make calibrar-auto` refeitos (`20261203_230623.csv`). A equipe:
"impecável na tomada de decisões, o trajeto foi devidamente seguido e não fez nada de proibido", mas "extremamente
lento". Parou no box com 4 cm atrás e 6 na frente; roda direita 0,5 cm fora, 3 cm de sobra à esquerda.
* **Lento:** nas retas a velocidade foi a de sempre (~23 cm/s); a diferença foi ~5 s travado em curvas. Bateria a
  **10,9 V (~25 %)**; na sessão mais rápida (21:19 de 03/12), 11,8 V. Com a bateria baixa falta força para sair do
  lugar nas curvas. Conduta: bateria carregada para correr.
* **Box:** chegou logo depois de uma curva fechada à direita; o meio entre as laterais ficou em −0,22 o trecho todo e
  a correção (`box_kp` 0,3, no máximo 0,08) não o trouxe de volta.
**Decisão:** `box_kp` 0,3 → **0,6** e `box_giro_max` 0,08 → **0,15**; `box_cm` 29,5 → **30,5** (`config.json`).

### D-061 — Pista da competição: linha branca em fundo preto, box preenchido, sem cruzamentos
*05/12/2026 · aceita*
**Contexto:** na competição a pista é **linha branca em fundo preto**, o box é um **quadrado branco preenchido** e não
há interseções; muitas curvas fechadas. Nada de memorizar a pista: o código se adapta ao **tipo** de pista.
**Decisão:**
* `visao.linha_clara` (true no `config.json`): a imagem é invertida antes de tudo (também no `calibrar.py`), e a
  linha branca vira a linha escura de sempre; faixas, continuidade, curvas e box valem iguais.
* `visao.limiar_modo` "adaptativo" (limiar único da imagem): o limiar local foi feito para ignorar áreas escuras
  grandes (sombras) e ignoraria o box preenchido.
* `controle.cruzamentos` false: linha deitada numa curva fechada nunca vira "cruzamento, seguir reto"; perdeu a
  linha numa curva, gira atrás dela. Seguir reto quando vinha reto (fim da linha) continua.
* O box preenchido é reconhecido como o de contorno (borda larga perto, nada estreito continuando): no teste
  sintético, quando a borda dele chega na faixa 1, como antes; `box_cm` vale para um box do mesmo tamanho.
* Testes passam a usar a configuração "de casa" explícita (não dependem do `config.json` da vez). Para voltar à
  pista de casa: `linha_clara` false, `limiar_modo` "local", `cruzamentos` true.
**Consequências:** 4 testes novos (177).

### D-062 — Calibrar sozinho esperando a largada
*05/12/2026 · aceita*
**Contexto:** na competição o cabo de rede e o teclado saem antes da largada: não dá para rodar o
`make calibrar-auto` no lugar, com a luz e a pista de lá.
**Decisão:** `visao.calibrar_parado` (true): com a ESP32 conectada e o robô esperando a largada, a cada 1 s o Otsu dos
últimos 15 quadros da região analisada (já invertida se `linha_clara`) dá branco e preto; com separação ≥ 25 em pelo
menos metade dos quadros, o detector passa a usar essa calibração (`DetectorLinha.usar_calibracao`). A tela mostra
"Calibrado parado: branco … preto … contraste …" (avisa contraste < 50). Sem linha e chão separados (mão na frente,
fora da pista), mantém a anterior. Ao largar, fica a última. `robocar/autocal.py`.
**Consequências:** 2 testes novos (179).

### D-063 — `make calibrar-auto` espera o botão de largada
*05/12/2026 · aceita*
**Contexto:** a equipe quer rodar `make calibrar-auto` pelo SSH, tirar o cabo e o teclado, pôr o robô na pista e só
então, apertando o botão, calibrar ali (com a luz e a pista da competição).
**Decisão:** `calibrar.py --auto --esp32 PORTA` (o que o `make calibrar-auto` roda agora) abre a ESP32, manda zero aos
motores e espera o botão de largada (como o `make movimento`); ao armar, manda parar (desarma: o robô não anda), abre a
câmera, calibra e salva (a saída vai para `dados/logs/calibrar-auto_*.txt`). `make calibrar-agora` = o comportamento
antigo (calibra na hora). A calibração parada da D-062 continua no `make carro`.
**Consequências:** 1 teste novo (180): espera o botão, desarma e não manda movimento.

### D-064 — Ajustes pela linha de comando e resumo de cada volta (subir a velocidade na pista oficial)
*05/12/2026 · aceita*
**Contexto:** com a pista oficial, a equipe quer chegar à maior velocidade que ainda completa a volta, sem decorar a
pista (D-061). Mudar o `config.json` a cada tentativa é lento e fácil de esquecer de desfazer.
**Decisão:** `seguir_linha.py --ajuste SECAO.CHAVE=VALOR` (repetível; `make carro OPCOES="--ajuste controle.v_max=0.5"`)
muda um parâmetro só naquela execução; o valor é lido como JSON (número, `true`/`false`) ou texto; chave
desconhecida para o programa antes de abrir a câmera. O `make decisoes` termina cada volta com uma linha
`--- RESUMO`: tempo, distância (encoder), velocidade média, quantas vezes perdeu a linha e quanto tempo girou
procurando, tempo com roda travando (destravar), v comandada média e como terminou. Com isso cada ajuste é comparado
pelo número, não pela impressão. Nenhum parâmetro depende do formato da pista.
**Consequências:** 4 testes novos (183). O `config.json` não muda: o valor que der certo é copiado para ele.

### D-065 — Pista oficial: curva fechada não é "fim da linha"; seguindo reto, linha ao lado = curva; mais força
*05/12/2026 · aceita*
**Contexto:** 1ª volta na pista oficial (`20261204_124248.csv`). Saindo de uma curva fechada para a direita, a linha
foi sumindo pela lateral: nos últimos 12 quadros só restava a ponta dela numa faixa, em +0,17 a +0,21 (abaixo de
`reto_max_erro` 0,25); 0,25 s antes estava em +0,62. A regra "linha sumiu indo reto" olhava só o último quadro e o
histórico de 8 quadros (0,13 s) também já tinha perdido o +0,62: ele seguiu reto (AVANCANDO) e, por 8 s, ignorou a pista
que aparecia à direita (+0,64), porque seguindo reto só vale linha perto do centro (regra dos braços de cruzamento, que
essa pista não tem). Além disso, no piso da pista as rodas com pouca força quase não andam: a 0,15 (seguir reto sem
linha) 1,6 cm/s; com a roda de dentro a 0,10 ela fica parada e o robô se arrasta.
**Decisão:** (1) a linha sumida sem cruzamento só é "indo reto" se o pior erro ficou até `reto_max_erro` nos últimos
`reto_historico_s` (0,4 s); senão é curva e ele gira para o lado dela. (2) Com `cruzamentos` false, seguindo reto
(fim da linha, não o box), a linha vista de um lado, longe do centro, por `readquirir_quadros` quadros = era curva:
passa a girar para esse lado (BUSCANDO), que readquire com as regras de sempre. Com `cruzamentos` true nada muda.
(3) `config.json` da competição: `v_max` 0,50, `v_min` 0,26, `roda_dentro_min` 0,15, `v_avanco` 0,25.
`make decisoes` não fala mais em "cruzamento" numa pista sem cruzamentos. Nenhuma regra usa o formato da pista.
**Consequências:** reproduzindo o log com o código novo, em 66,18 s ele gira para a direita em vez de seguir reto.
5 testes novos (188). Em aberto: de ~19 s em diante o robô andava 3 a 4 vezes mais devagar com a mesma força (ver se
encosta em algo, se uma roda patina no eixo ou se o piso muda).

### D-066 — Pista oficial: curva não acelera, busca gira em volta da roda de dentro, box falso e arrasto
*05/12/2026 · aceita*
**Contexto:** 3 voltas na pista teste da competição (`20261204_130240.csv`). (1) Nas curvas fechadas a média das
rodas subia para 0,47–0,51 e a roda de fora para 0,86, contra 0,47/0,49 na reta: o que faltava à roda de dentro
(`roda_dentro_min`) ia para a de fora (D-046). A equipe viu "acelera na curva e desacelera na reta". (2) Com a roda
esquerda mandada em ré (giro de busca para a esquerda, −0,40 a −0,90), o encoder dela não se mexe (0 cm/s em 220
janelas; em casa, 03/12, −5,7 cm/s): o robô não girava e parava por linha perdida (voltas 2 e 3). Para a direita (a
esquerda para a frente) gira normalmente. (3) Box falso num grampo, 0,05 s depois de achar a linha em −0,97 no fim de
uma busca; nas entradas de box de verdade (pista de casa) a linha estava até 0,35 do centro. (4) Entrando em AVANCANDO
logo depois de uma busca, a velocidade herdava os ~0,09 da aceleração a partir do zero e ficava assim: 8 s parado.
**Decisão:** (1) `roda_fora_max`: a roda de fora nunca passa disso (padrão 1,0 = como antes; competição 0,60, um
pouco acima da reta 0,50: ainda vira forte, mas a curva fica mais lenta que a reta). (2) `busca_roda_dentro`: roda de
dentro do giro de busca em fração de `v_busca` (padrão −1 = gira no lugar; competição 0 = freada, o robô gira em
volta dela, sem precisar de ré). Roda em 0 de propósito não aciona o destravar. (3) Entrada do box só conta seguindo
com |erro| até `box_erro_max` (competição 0,6) e a partir de `box_apos_busca_s` (0,5 s) depois de uma busca.
(4) AVANCANDO nunca abaixo de `min(v_min, v_avanco)`.
**Consequências:** reproduzindo o log com o código novo, o box falso da volta 1 não acontece. 6 testes novos (194).
Em aberto: conferir na bancada por que a roda esquerda não dá ré (motor, redução, driver ou fio).

### D-067 — Pista oficial: virar assim que a faixa de longe vê a curva, e com mais força
*05/12/2026 · aceita*
**Contexto:** `20261204_133233.csv`, 5 largadas na pista teste. Em todas as perdas de linha nos grampos, o comando ficava
no limite (roda de dentro 0,15, de fora 0,60) por 0,3 a 0,8 s antes de perder a linha. A faixa de longe vê o grampo
~0,4 s antes, e com `kp` 0,30 e `k_frente` 0,2 a correção só ficava forte quando a de perto já estava longe do meio.
A equipe viu o mesmo ("faz a curva tarde e perde a fita"). As outras falhas vieram depois disso: passou reto e seguiu as
letras do logo do Senac com a escrita "Engenharias" (fotos 18–32); perto do box, girando, ficou de frente para o box
preenchido sem reconhecê-lo (fotos 0172–0176; ver D-068).
**Decisão:** só `config.json` da competição: `kp` 0,30 → 0,40 e `k_frente` 0,2 → 0,45 (começa a virar quando a faixa
de longe vê a curva), `severidade_max` 0,6 → 0,4 (freia antes), `giro_max` 0,35 → 0,45, `roda_dentro_min` 0,15 → 0 (a
roda de dentro pode frear: o robô gira em volta dela) e `roda_fora_max` 0,60 → 0,70. Com o longe em −0,4 e o perto no
meio: rodas 0,05/0,47 (antes ~0,32/0,50). Média das rodas na curva fechada 0,35; na reta 0,50.
**Consequências:** 2 testes novos (196). Se ziguezaguear nas retas: `--ajuste controle.kp=0.3`. Se ficar lento demais
nos S: `--ajuste controle.severidade_max=0.5`.

### D-068 — Box preenchido visto de qualquer ângulo (mancha branca maciça)
*05/12/2026 · aceita*
**Contexto:** `20261204_133233.csv`, largada perto do box: perdeu a linha no grampo logo antes dele e, no giro de busca,
o box branco preenchido encheu a imagem como uma mancha só, inclinada (fotos 0172–0176). As 4 faixas viam "largo"
e a regra do box (borda perpendicular com a linha chegando nela, D-047/D-061) não vale vista de lado: ele girou até
desistir. A pista tem uma linha contínua e nenhum cruzamento; as outras áreas brancas grandes são o logo do Senac com
a escrita "Engenharias" (uma vez na pista), com letras cortando a mancha.
**Decisão:** `visao.box_cheio`: a maior mancha da região analisada ocupa ≥ `box_cheio_area_frac` (competição 0,30;
0 = desligado) da área e ≥ `box_cheio_altura_frac` (0,8) da altura, e é maciça (área / casca convexa ≥
`box_cheio_solidez` 0,97; o box 1,00, o logo 0,91–0,95). O controle entra no box por ela só com `cruzamentos` false,
sem nenhuma linha fina válida à vista, depois de `box_tempo_minimo_s`, em `box_cheio_quadros` (3) quadros seguidos,
inclusive girando (BUSCANDO); então anda `box_cheio_cm` (25: a mancha já chega na borda de baixo da imagem, ~14 cm do
eixo, + 10,75) corrigindo para o meio da mancha, e para. O log ganha a coluna `box_cheio`; `make decisoes` explica.
Antes de aceitar, cheguei a desfazer a regra pensando que a mancha era o logo; a equipe corrigiu: 0172–0176 é o box.
**Consequências:** nas 478 fotos das 3 sessões de 05/12, passa só nas do box (0172–0177) e numa (0088) com o robô
sendo carregado pela equipe; nenhuma do logo/"Engenharias". 0,12 ms por quadro. 7 testes novos (203). `box_cheio_cm`
a conferir na pista (medir as sobras no box).


### D-069 — Box preenchido: a borda de entrada só conta com branco maciço acima dela
*05/12/2026 · aceita*
**Contexto:** a equipe ainda via o robô parar em "box" no meio da pista. Rodando a visão atual nas 478 fotos das 3
sessões de 05/12, a regra da borda (D-047/D-061: a linha termina numa borda larga sem nada estreito continuando acima)
passa em 18: no box de verdade (0173–0177) e também na placa do logo do Senac (5 fotos), na escrita "Engenharias" com
a linha, na linha deitada de grampos (4), numa mão da equipe e numa mesa. Medindo a região acima da borda, na largura
dela: o box é branco em 0,78–0,84 e maciço (solidez 1,00); o logo também é branco (0,81–0,84), mas as letras cortam a
mancha (solidez 0,76–0,92); grampo e "Engenharias" 0,10–0,22; a mão 0,50 (solidez 0,75).
**Decisão:** `visao.box_preenchido_frac` (competição 0,6; 0 = desligado, pista de casa): com ele, a borda só é entrada
do box se a região acima dela, na largura dela, for branca em ≥ 0,6 e maciça (≥ `box_cheio_solidez` 0,97). O box
"vazado" pelas duas laterais (D-047) fica desligado: o box preenchido não tem laterais.
**Consequências:** nas fotos, só o box (0173–0177) e a mesa (robô na mão) passam. 2 testes novos (205). Se o box de
verdade deixar de ser visto de frente: `--ajuste visao.box_preenchido_frac=0.5` (o `box_cheio`, D-068, continua valendo).

### D-070 — Velocidade pela pista: máximo só na reta confirmada, freia pela tendência e giro de busca com rampa
*05/12/2026 · aceita*
**Contexto:** a equipe pediu o máximo de velocidade nas retas e frear perto das curvas, respeitando o chassi, e o robô
ainda morria em curvas fechadas. Até aqui a velocidade era só função do erro do quadro atual (`v_max` 0,50 na reta,
`v_min` 0,26 com o erro ≥ `severidade_max`): voltava a acelerar entre duas curvas de um S (a 2,0/s vai de 0,26 a 0,50 em
0,12 s) e não usava a tendência dos quadros anteriores. Morte no grampo (`20261204_133233.csv`, volta 3, fotos
0143–0152): 2 s com a linha na borda esquerda (−0,9 a −1,08) e o comando no limite; perdeu, e no giro de busca em volta
da roda esquerda freada, com a direita a 0,40, as fotos 0149–0152 são iguais: 1,5 s sem sair do lugar, depois "linha
perdida". Nesse giro a roda freada é a do encoder: o destravar (D-041) não tem como saber se anda (D-066).
**Decisão:**
- **Reta confirmada** (`v_reta`, competição 0,70; 0 = desligado): com a linha vista até a faixa `reta_faixas` (3) e
  a severidade ≤ `reta_sev` (0,12) nos últimos `reta_confirma_s` (0,25 s), o teto passa de `v_max` para `v_reta`, e a
  roda de fora pode ir até ele. Sai disso no quadro em que a curva aparece. A subida continua limitada por `acel_max`
  (2,0/s ≈ 0,4 g, abaixo dos 0,47 g em que o chassi empina, D-030); frear não tem limite.
- **Previsão** (`prever_s`, competição 0,15 s): a severidade também usa o erro de longe previsto pela variação dos
  últimos quadros (filtrada, limitada a 3/s), só quando ele está saindo do meio.
- **Pico seguro** (`sev_decai`, competição 1,5/s): a severidade que vale para a velocidade segura o pico e cai 1,5 por
  segundo (de 0,4 a 0 em ~0,27 s): no S, não acelera entre as curvas.
- **Busca com rampa** (`busca_rampa` 0,8/s depois de `busca_rampa_apos_s` 0,25 s, até `busca_v_max` 0,75): se não achou
  a linha logo, a roda de fora do giro ganha força.
- O log ganha a coluna `reta`; o resumo do `make decisoes` mostra a fração do tempo em reta confirmada e a v máxima.
**Consequências:** rodando o controle novo sobre os quadros das 9 voltas de 05/12: as decisões (estados) são as mesmas;
a reta confirmada fica em 10–35 % do tempo seguindo, a v média comandada sobe de ~0,30–0,36 para ~0,31–0,40 (a pista de
teste é quase só curva). Das 16 saídas de reta confirmada, a curva forte (erro ≥ 0,4) chegou entre 0,15 e 1,4 s depois.
8 testes novos (213). Se sair da linha logo depois das retas: `--ajuste controle.v_reta=0.6`; se estiver estável,
experimentar `--ajuste controle.v_reta=0.8`.

### D-071 — Pista oficial com cruzamentos e loops: cruzamento só com a linha continuando acima da faixa larga
*05/12/2026 · aceita*
**Contexto:** a equipe avisou que a pista oficial pode ter loops, bifurcações e cruzamentos; a pista de teste não tem.
Com `cruzamentos` false (D-061/D-065), um cruzamento de verdade viraria "curva": seguindo reto, o braço de um lado
mandaria girar para ele. Com `cruzamentos` true como na pista de casa, toda faixa "larga" conta como cruzamento, e no
log das 12:42 a linha deitada de uma curva era larga (`cruzamento` = 1) no quadro em que a linha sumiu: o robô teria
seguido reto (o caso da D-065).
**Decisão:** a visão passa a dizer se a linha estreita **continua acima da faixa larga**, perto de onde a linha chega
(`cruzamento_continua`; já era calculado para o box, D-047). Com `controle.cruzamento_exige_continuacao` true
(competição; padrão false, pista de casa igual a antes), só é cruzamento se isso foi visto nos últimos
`cruzamento_memoria_s` (0,8 s): aí segue reto pelo critério do cruzamento e ignora a linha dos lados durante esse
AVANCANDO. Sem isso, a faixa larga é curva/fim: vale o critério da reta (D-065) e, seguindo reto, a linha de um lado
manda girar para ela. O box preenchido (D-068) deixa de depender de `cruzamentos` false (um X de fita não é mancha
maciça). `config.json`: `cruzamentos` true + `cruzamento_exige_continuacao` true. Log ganha `cruz_continua`; o
`make decisoes` só fala em cruzamento quando a linha continuou.
**Consequências:** nos 3 logs de 05/12 as decisões repetidas pelo controle novo são as mesmas (os logs não têm a coluna
nova: nenhuma faixa larga conta como cruzamento). Cruzamento, X, curva deitada e box testados em imagens sintéticas;
falta ver num cruzamento de fita de verdade. 7 testes novos (220). Se na pista de teste ele seguir reto onde era curva:
`--ajuste controle.cruzamentos=false`.
**Atualização (05/12, mesmo dia):** a equipe confirmou que a pista oficial **não** tem cruzamentos, loops nem
bifurcações (segue o regulamento: linha preta de 20 mm em fundo claro; a linha branca em fundo preto é só a pista de
teste do evento). `config.json` volta a `cruzamentos` false; o código fica, desligado por padrão, testado com os
ajustes ligados.

### D-072 — Física da curva aplicada: giro proporcional à velocidade (ω = v·κ)
*05/12/2026 · aceita*
**Contexto:** a equipe pediu uma pesquisa sobre aerodinâmica e sobre como fazer curvas, aplicada na prática. Contas
para o robô de hoje (697 g, ~16,5 × 13,5 cm):
- **Aerodinâmica:** arrasto F = ½·ρ·Cd·A·v² com ρ 1,2 kg/m³, Cd ≈ 1 (caixa), A ≈ 0,0135 m², v 0,6 m/s → ~0,003 N,
  0,04 % do peso (6,8 N) e dezenas de vezes menor que o atrito de rolamento. Não pesa; sucção por ventoinha (usada em
  seguidores de linha de competição para aumentar a aderência) seria mudança de chassi, fora do software.
- **Curva:** sem escorregar, v ≤ √(μ·g·R): com μ 0,8 e o raio mínimo do regulamento (100 mm), 0,89 m/s (03_hardware.md
  §5). Tombar de lado: ~1 g (D-026; o chassi novo não foi recalculado). Nos grampos ele anda a ~20 cm/s (v 0,26):
  0,2²/0,1 = 0,4 m/s² ≈ 0,04 g, uns 20 vezes abaixo do limite. O que limita é **ver** a curva: a imagem começa 14 cm à
  frente do eixo e, num raio de 100 mm, a linha sai pela lateral da imagem; e o atraso do laço câmera → motor.
- **Como fazer curva** (seguidores de linha, micromouse, pure pursuit): frear antes da curva, em linha reta (D-070);
  limitar a velocidade pela curvatura; olhar mais longe quanto mais rápido; e girar com ω = v·κ, ou seja, a diferença
  entre as rodas para seguir uma curva cresce com a velocidade. O controle usava a mesma diferença em qualquer
  velocidade: ajustado até `v_max` 0,50, a 0,70 (D-070) faria as curvas abertas ~40 % mais abertas que a linha.
**Decisão:** `controle.giro_pela_velocidade` (competição true): acima de `v_max` a correção e o `giro_max` crescem com
v / `v_max`; abaixo, nada muda (curvas fechadas e grampos como na D-067). Na reta confirmada a roda de fora não tem o
limite `roda_fora_max` (a correção ali é pequena e precisa de espaço para os dois lados).
**Consequências:** 2 testes novos (222). Limitar a velocidade pelo raio medido (√(a·R)) precisa da geometria do chão na
imagem; fica para depois do reconhecimento guiado.

### D-073 — Busca mais longa, com troca de lado e rampa mais cedo
*05/12/2026 · aceita*
**Contexto:** a equipe disse que o robô vai mal principalmente em curvas fechadas, perdendo a linha. Contando todas as
buscas (BUSCANDO) dos logs das 13:02 e 13:32: 30 buscas; as que acharam a linha levaram 0,04–1,0 s (a maioria
0,3–0,9 s), quase sempre depois de o erro de perto andar até a borda (|erro| > 0,75) com uma faixa só. Todas as 6
mortes por "linha perdida" foram a busca esgotando os 1,5 s; 5 delas girando para a esquerda, em volta da roda esquerda
freada (ela não dá ré; nas fotos 0149–0152 o robô não saiu do lugar). Girando para a direita o encoder mostra o robô
girando rápido.
**Decisão:** `controle.busca_inverter_s` (competição 1,2 s; 0 = nunca): sem achar a linha nesse tempo, a busca inverte
o lado uma vez e a rampa de força (D-070) recomeça. `tempo_busca_s` 1,5 → 3,0 s no `config.json` (parar perde a volta
de qualquer jeito). Rampa mais cedo e mais forte: `busca_rampa_apos_s` 0,25 → 0,15 s, `busca_rampa` 0,8 → 1,0/s (até
`busca_v_max` 0,75).
**Consequências:** 2 testes novos (224). Fica a conferir na pista se o giro para a esquerda anda com 0,75 na roda
direita; se não andar, é mecânica/elétrica da roda esquerda (pedido de teste de bancada em aberto).

### D-074 — Curvas: a roda de dentro nunca fica freada; "travado pela câmera" com força que não desfaz a curva
*05/12/2026 · aceita (desfaz parte da D-067)*
**Contexto:** `20261204_160538.csv` (2 voltas com D-067 a D-073): "desacelera demais nas curvas e ainda perde a linha".
Na volta 2 o robô ficou **15 s parado** numa curva comum (perto −0,08, longe −0,57) com E 0,00 / D 0,67: fotos
0133–0160 idênticas, encoder parado. Virando à direita (E 0,70 / D 0,00), a imagem ficou parada 3 s enquanto o encoder
da roda esquerda contava 180 cm/s: ela patinava no lugar. Medindo em todos os logs de 05/12 quanto a linha anda na
imagem em 0,15 s com o comando de curva forte: com a roda de dentro em 0,15 (13:02, 13:32), 0,10–0,14 e 15–40 % dos
quadros parados; com ela em 0 (16:05), 0,018 e 82 % parados. No piso da pista de teste, girar em volta da roda freada
não funciona: a outra não arrasta a freada (ou patina). O "TRAVADO virando" novo do resumo dá 21,6 s na volta 2 de 16:05
e 2–6 s por volta em 13:32. O destravar (D-041) não agia: estava desligado com uma roda em 0 (D-066) e o único encoder
conta mesmo patinando. Somar força igual às duas rodas, como ele fazia, também tiraria a diferença entre elas (o robô
deixaria de virar).
**Decisão:**
- `config.json`: `roda_dentro_min` 0 → 0,15 (como em 13:02/13:32) e `busca_roda_dentro` 0 → 0,4 (na busca, a roda de
  dentro roda devagar para a frente, 0,16 a 0,30 com a rampa: o robô gira num arco de ~12 cm em vez de travar).
- **Travado pela câmera** (`trava_visao_s` 0,5; `trava_visao_tol` 0,02; `trava_visao_max` 0,3): virando forte (rodas
  diferentes em ≥ 0,3) e o erro de perto sem mudar mais que 0,02 por 0,5 s, a força cresce `destravar_taxa` por
  segundo até a imagem mudar.
- Toda força extra (este e o destravar do encoder) agora **multiplica** as duas rodas na mesma proporção: a mais
  rápida ganha a força e a curva continua a mesma; em reta é igual a antes.
- `v_min` 0,26 → 0,30 e `severidade_max` 0,4 → 0,5 (parte da lentidão nas curvas era o robô travado; pede mais
  velocidade).
- `make decisoes`: o resumo mostra os segundos "TRAVADO virando (imagem parada)".
**Consequências:** repetindo o controle novo sobre a volta 2 de 16:05, a força extra entra em 0,5 s no trecho travado e
mantém a proporção das rodas. 3 testes novos, 3 atualizados (227). Se nas curvas ele abrir demais (sair por fora):
`--ajuste controle.roda_dentro_min=0.1`; se ainda travar: `--ajuste controle.trava_visao_max=0.5`.

### D-075 — Desfaz a força extra da D-074 nas curvas e na busca ("o carrinho enlouqueceu")
*05/12/2026 · aceita (desfaz parte da D-074)*
**Contexto:** com a D-074 o robô "saiu andando que nem um louco, sem seguir linha nenhuma" (log `20261204_161947.csv`, analisado na D-076).
Repetindo o controle da D-074 sobre os logs de 05/12 (13:32, 13:58, 16:05), ele mandaria uma roda a **1,0** em
centenas de quadros onde o log tinha no máximo 0,70–0,75: 1154 quadros seguindo e 46 buscando na volta 2 de 16:05;
na busca, até 94 quadros por volta (os logs nunca passaram de 0,75). Três causas, todas da D-074:
- **Travado pela câmera dispara em curva normal:** numa curva de raio constante o erro de perto também fica parado. Em
  13:58 (13,6–14,5 s) o robô andava (~6 cm/s, encoder contando) com o erro entre −0,04 e −0,06 e ele somaria força.
  O mesmo em 16:05 aos 5,0 s.
- **Destravar com a roda de dentro devagar:** com a roda de dentro a 0,15 (curva) ou 0,16 (busca) o único encoder
  (esquerdo) quase não conta virando para a esquerda. A D-066 o desligava só com uma roda em **0**; com 0,15 ele passou
  a valer e a multiplicação proporcional levava a roda de fora a 1,0.
- **Busca em arcos largos:** a roda de dentro era `busca_roda_dentro` × a velocidade **da rampa** (até 0,30 com 0,75
  fora), e não × `v_busca` como diz a configuração: arcos rápidos por até 3 s, pegando outros trechos da pista.
**Decisão:**
- `trava_visao_s` 0,5 → 0 no `config.json` (o código fica, desligado; só serve onde curva constante e trava se
  distinguem).
- `controle.destravar_roda_min` (novo; padrão 0 = como antes, competição 0,25): o destravar só age com as duas rodas
  acima disso (largada, reta); roda de dentro devagar não é trava.
- Busca: roda de dentro = `busca_roda_dentro` × `v_busca` (0,16 fixo); a rampa só mexe na de fora (até 0,75), como no
  giro testado em 16:05, mas sem a roda freada.
- `v_min` 0,30 → 0,26 e `severidade_max` 0,5 → 0,4 de volta (valores testados em 16:05): uma mudança por vez; o ganho
  de velocidade nas curvas vem de não travar.
- Resumo do `make decisoes`: "TRAVADO virando" exige o erro de longe parado também (16:05: 19,8 s; 13:58: 0).
**Consequências:** o controle novo sobre os mesmos logs nunca passa de 0,76 em nenhuma roda (seguindo, buscando ou
seguindo reto) e não soma força nenhuma; a roda de dentro continua ≥ 0,15. 1 teste novo, 2 atualizados (228). Fica
a conferir na pista se ainda trava em alguma curva com a roda de dentro a 0,15 (13:02/13:32 andavam).

### D-076 — Freio de entrada: saindo rápido de uma reta, a roda de dentro pode frear por um instante
*05/12/2026 · aceita*
**Contexto:** `20261204_161947.csv` (2 voltas com a D-074, "o carrinho enlouqueceu"). Nas duas voltas a reta da largada
foi a ~85 cm/s (`v_reta` 0,70) e, no grampo para a esquerda aos ~118 cm, a velocidade comandada caiu para 0,30 com a
roda de dentro a 0,15, mas o encoder continuou a 60–70 cm/s: menos PWM não freia, o robô segue embalado. Passou direto
(fotos 0006–0007) e as buscas em arcos (D-075) completaram o "louco". As 4 saídas de reta rápida das 2 voltas perderam
a linha. O mesmo grampo em 16:05, com a roda de dentro em 0 (D-067), que na ESP32 armada é **freio**: o encoder caiu de
~78 para ~10 cm/s em 0,3 s e ele fez a curva; das 9 saídas de reta de 16:05, só 1 perdeu a linha. O problema da D-067 era
a roda freada o tempo todo: em curva lenta o robô travava (D-074). O box em que ele parou nas duas voltas era o de
verdade (igual às fotos 0172–0176 de 13:39). O resumo do `make decisoes` dizia "GIRA para a direita" em toda busca: ele
olhava só se a roda esquerda era > 0, e desde a D-066 as duas são.
**Decisão:**
- `controle.freio_entrada_s` (competição 0,5 s; 0 = desligado): quando a velocidade comandada cai
  `freio_entrada_queda` (0,15) abaixo do máximo dos últimos 0,3 s, e esse máximo era ≥ `freio_entrada_v` (0,55),
  `roda_dentro_min` vale 0 por `freio_entrada_s`: a roda de dentro pode ir a 0 (freio) e o robô vira freando, como em
  16:05. Depois volta a 0,15. Só dispara de novo depois de acelerar outra vez.
- `make decisoes`: o lado do giro de busca vem da roda mais rápida.
**Consequências:** repetindo o controle sobre os logs de 05/12: 1 a 3 janelas de freio por volta, de 0,01 a 0,44 s,
sempre nas saídas de reta; no resto a roda de dentro fica ≥ 0,15 e nenhuma roda passa de 0,76. 4 testes novos (232). A
conferir na pista: se ainda passar direto, `--ajuste controle.v_reta=0.6`; se travar logo depois de uma reta,
`--ajuste controle.freio_entrada_s=0.3`.

### D-077 — Memória do lado da curva (linha vizinha ignorada) e destravar pela roda do encoder
*05/12/2026 · aceita*
**Contexto:** `20261204_163651.csv` (2 voltas com D-076; a 1ª foi a primeira a chegar às serpentinas, 1443 cm). O freio
de entrada funcionou: as 4 saídas de reta rápida (70–81 cm/s) fizeram a curva. Três problemas novos:
- **Linha vizinha:** nas duas voltas, virando para a direita com a linha na borda (+0,80/+0,83), no quadro seguinte ela
  "apareceu" do outro lado (−0,05 e −0,98; −0,975): era o trecho vizinho da serpentina, a poucos cm (foto da pista). Na
  volta 2 o controle virou atrás dela, a busca foi para a esquerda (o "último lado visto" passou a ser o da vizinha),
  pegou a vizinha a −0,98 e morreu girando 3 s. Em todos os logs de 03–05/12 isso só aconteceu nessas 2 voltas (é a
  primeira vez que o robô chegou às serpentinas) e as duas perderam a linha.
- **Travado 6,4 s** (volta 1, 7,5–13,9 s) com E 0,59 / D 0,18, encoder (esquerdo) e imagem parados. O destravar não agiu
  porque a D-075 exigia as duas rodas acima de 0,25.
- Na volta 1, a busca para a direita inverteu em 1,2 s (D-073) e pegou uma linha à esquerda.
**Decisão:**
- `controle.salto_max` (competição 0,6; 0 = desligado) e `salto_lado_min` (0,35): seguindo, com o erro anterior de um
  lado (≥ 0,35) e o novo do outro, a mais de 0,6, em até 0,15 s, a linha nova é outra: ignora e passa a BUSCANDO do lado
  em que estava; a regra de lado coerente já rejeita a linha do outro lado longe do centro. A linha de verdade não
  atravessa a imagem num quadro (1/60 s).
- `controle.destravar_encoder` (competição "esquerda"): o destravar olha só o comando da roda cujo encoder conta. Com
  ela ≥ 0,25 e o encoder parado é trava; com ela por dentro a 0,15 (curva para a esquerda) não age, como na D-075.
- `busca_inverter_s` 1,2 → 2,0 s: com a roda de dentro rodando (D-075) o giro para a esquerda anda; inverter cedo
  levava a outra linha.
- `make decisoes`: "LINHA VIZINHA ignorada" nesses casos.
**Consequências:** repetindo o controle sobre os logs de 05/12: o salto dispara só nos 4 quadros das voltas de 16:36 (os
casos reais); o destravar só age em trechos em que o encoder andou ≤ 0,6 cm (16:36: o travamento de 6,4 s; 16:05: os
travados conhecidos). 5 testes novos (240). Planejar a curva inteira e executá-la às cegas não foi feito: sem
giroscópio e com um só encoder (que patina) o robô não sabe quanto girou, e um erro de 20° no grampo o deixaria sem
nenhuma informação. O que limita é a câmera não ver a curva fechada (imagem começa a 14 cm; raio mínimo 100 mm).
