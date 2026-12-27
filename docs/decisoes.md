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

### D-078 — Volta ao código da D-073
*05/12/2026 · aceita*
**Contexto:** depois das D-074 a D-077 (roda de dentro em 0,15, reforço e trava pela câmera, freio de entrada, filtro
de salto de linha, destravar pela roda do encoder) e do `make guiado`, a equipe avaliou que o robô só piorou
("enlouqueceu" às 16:19; perdeu as 2 voltas das 16:36) e pediu para voltar ao código que rodou às 16:05.
**Decisão:** commit de revert (o histórico fica) que deixa a árvore idêntica à da D-073. As linhas de teste das 16:05,
16:19 e 16:36 continuam registradas em [06_testes.md](06_testes.md). A análise foi refeita do zero a partir do log
das 16:05 (D-079 e D-080).
**Consequências:** 224 testes, como na D-073.

### D-079 — Linha deitada no ápice do grampo é curva, não cruzamento
*05/12/2026 · aceita*
**Contexto:** refazendo a análise das perdas de linha de 04/12 (13:32, 13:58, 16:05, 16:19 e 16:36): 38 das 51
perdas tinham uma faixa "larga" (cruzamento) nos 0,6 s antes, e quase todas aconteceram com a velocidade já no mínimo
(`v` 0,26), ou seja, não por excesso de velocidade. Nas fotos 0051–0054 das 16:05: no grampo para a direita a faixa de
longe vê a linha inclinada, que numa faixa de ~24 px de altura vira um trecho largo saindo da linha para um lado só.
Como "cruzamento" ela e as de cima eram descartadas; o erro de longe caía de 0,64 para 0,08 e depois 0,04 (= o de
perto), o controle endireitava (u de 0,25 para −0,02, "RETO" na tela) e o robô saía pela tangente. A pista (oficial e de
teste) não tem cruzamentos.
**Decisão:** `visao.curva_deitada` (competição true; padrão false): numa faixa larga, se o trecho sai da linha (vinda
da faixa de baixo) para um lado só (lado curto ≤ `curva_deitada_curto_rel` 1,5 × largura da linha), tem até
`curva_deitada_max_frac` 0,6 da imagem e não é maciço (preenche ≤ `curva_deitada_cheio_max` 0,85 do retângulo dele: a
linha inclinada preenche 0,53–0,81 nas fotos; a placa do logo e mãos, 0,86–0,99), ele vale como linha, pelo centro
(posição média da linha naquela faixa). As faixas acima continuam ignoradas (podem ser o outro braço do grampo). A
continuidade entre faixas mede a ponta do trecho mais perto da faixa de baixo. Borda de box e cruzamento saem para os
dois lados e não mudam; a borda continua sendo vista pelo reconhecimento do box.
**Verificação:** reconstruindo os quadros pelas máscaras das 542 fotos de 04/12: 78 mudam; nos grampos o erro de longe
fica em 0,57–0,77 para o lado da curva (antes 0,04–0,34); box e box cheio não mudam em nenhuma foto; as mudanças fora da
pista (letras, mão, placa) ficam no mesmo lado ou com o robô já perdido.
**Consequências:** 2 testes novos (226).

### D-080 — Freio da roda de dentro com limite de tempo
*05/12/2026 · aceita*
**Contexto:** "desacelera demais nas curvas". O firmware usa o DRV8833 em *slow decay*: comando 0 com a ESP32 armada
é freio (IN1 e IN2 altos). Com `roda_dentro_min` 0 (D-067), no log das 16:05 a roda de dentro ficou em 0 em 21
freadas. As normais duraram 0,15–0,27 s, e a da saída da reta da largada, 0,83 s (64 → 19 cm/s pelo encoder): é o
freio que faz a curva depois da reta rápida (às 16:19, com 0,15 na roda de dentro, ele passou direto). Duas não
acabaram: 15,6 s parado com E 0,00 / D 0,67 (imagem idêntica o tempo todo; volta 2, 22–37 s) e 3,1 s com a roda de
fora patinando (encoder a 176 cm/s, imagem parada). O robô não gira em volta de uma roda freada, e o destravar não age
com uma roda em 0 (de propósito: é o pivô da busca).
**Decisão:** `controle.freio_dentro_max_s` (competição 0,6 s; padrão 0 = sem limite): seguindo a linha, se a roda de
dentro fica em 0 por mais que isso, ela passa a `roda_dentro_apos_freio` (0,10, PWM ~0,26). A conta zera quando a
roda de dentro volta acima de 0 ou o robô sai de SEGUINDO. Com as duas rodas comandadas, o destravar volta a valer
se o encoder não andar. A busca não muda.
**Consequências:** no log das 16:05 só as duas travadas e o fim da freada de 0,83 s mudariam. 2 testes novos (228).

### D-081 — Não trocar a linha pelo trecho vizinho da serpentina
*05/12/2026 · aceita*
**Contexto:** a equipe relatou que, virando, o robô às vezes vê "outro pedaço mais distante nada a ver" e se perde.
Nos logs: às 16:36, virando à direita com a linha na borda (+0,83 e +0,67), no quadro seguinte (16 ms) o erro de perto
foi para −0,05 e −0,02, o trecho vizinho da serpentina no meio da imagem; o robô seguiu ele e perdeu as duas voltas.
A visão aceitava porque o salto é comparado com `salto_max_frac` 0,35 (112 px), largo demais para um quadro: girando
rápido a linha anda ~10–20 px por quadro (|Δerro| entre quadros: p99 0,08). E depois de a linha sumir pela borda, a
busca aceita linha perto do centro de qualquer lado: nas readquiridas de 04/12, as que vieram do meio 0,04–0,05 s após
a linha sair pela borda duraram 0,2–0,3 s; as boas voltaram pela borda do lado do giro (|erro| 0,45–1,0) em 0,17–1,3 s.
**Decisão:** (1) `visao.salto_quadro_frac` (competição 0,12; padrão 0): numa faixa, um trecho a mais de 0,12 × largura
(38 px) de onde a linha estava no quadro anterior não vale (a faixa fica sem linha); o limite multiplica pelos quadros
sem vê-la, então uma readquirida legítima volta em poucos quadros. (2) `controle.busca_borda_s` (competição 0,4 s;
padrão 0): se a linha sumiu pela borda (|erro| ≥ `busca_borda_erro` 0,6), nesse começo da busca só vale linha do lado
do giro com erro × lado ≥ `busca_borda_min` 0,3. Depois, ou com a busca invertida, vale a regra de antes.
**Consequências:** com o filtro (1) ligado, os 52 testes de visão (cruzamentos, X, box, readquirir) continuam
passando. 3 testes novos (231).

### D-082 — A câmera não perde a linha atravessada; mais peso no ponto de longe
*05/12/2026 · aceita*
**Contexto:** a organização confirmou que o robô pode fazer a curva antes (o eixo não precisa ficar sobre a linha); o
que vale é não sair dela. Pedido da equipe: identificada a mudança de direção, virar de modo que a câmera sempre
acompanhe a linha. No teste das 17:39 (D-079 a D-081), volta 2: virando à esquerda num grampo, a linha ficou
atravessada na diagonal e larga em **todas** as faixas (foto 0106). A D-079 só aceitava a faixa larga com uma faixa
fina embaixo, então a linha foi dada como perdida com ela na frente da câmera: 86 % dos quadros de busca das 17:39 (46 %
às 16:05, 34 % às 16:36) tinham faixa larga e nenhuma válida. A busca inverteu para a direita (lado errado). Além
disso, a roda de dentro oscilava 0,000–0,012 (PWM ~0,19, abaixo da zona morta: freio igual) e cada valor > 0 zerava a
conta da D-080 (1,2 s travado), e na busca, girando em volta da roda direita freada com a esquerda a 0,75, o encoder
andou 0,03 cm em 1,7 s.
**Decisão:**
- `visao.curva_deitada_sem_base` (competição true): sem linha fina embaixo, o trecho largo não maciço vale como
  linha; acima de uma faixa deitada, só outro trecho largo que continua o de baixo (a linha subindo na diagonal). A
  continuidade entre faixas mede a distância entre os trechos. Nova saída `n_deitadas`: o box cheio continua exigindo
  nenhuma linha fina, e a borda do box se mede pela linha fina.
- Freio da roda de dentro (D-080): "freada" = comando ≤ 0,05 (não só 0), e a regra vale também na busca: depois de
  `freio_dentro_max_s` girando em volta da roda freada, ela anda a `roda_dentro_apos_freio`.
- `config.json`: `kp` 0,40 → 0,25 e `k_frente` 0,45 → 0,60 (mesma soma 0,85 na reta): na curva o robô vira mais cedo e
  mais forte pelo ponto de longe, cortando por dentro, para a câmera acompanhar a linha.
**Verificação:** nas 656 fotos de 04/12, 67 passam a ter linha onde antes não havia nenhuma (17:39: fotos 0103–0114 com
erro de longe −0,38 a −0,47, "vire à esquerda"). Nenhuma foto muda o box com histórico curto; encadeando as fotos (0,5 s
entre elas) uma foto das 16:30 em cima da placa do Senac, com o robô já fora da linha, vira box (artefato do histórico
da reconstrução; conferir na pista).
**Consequências:** 4 testes novos e 1 ajustado (235). A placa maciça continua descartada.

### D-083 — Pista com as cores do regulamento: linha preta em fundo branco
*05/12/2026 · aceita*
**Contexto:** a equipe vai testar numa outra pista, com as cores do regulamento (linha **preta** em fundo **branco**).
O `config.json` estava para a pista de teste do evento (linha branca em fundo preto, box branco preenchido, D-061,
D-068, D-069).
**Decisão:** só o `config.json` muda, voltando aos valores da linha preta já testados em casa antes da D-061:
`linha_clara` false (sem inverter a imagem), `limiar_modo` "local" (sombras e cantos escuros grandes não viram linha),
`box_cheio_area_frac` 0 e `box_preenchido_frac` 0 (box de contorno, como no regulamento). As correções de curva (D-079 a
D-082), a busca e o controle não dependem das cores e ficam como estão. Nenhum código muda.
**Consequências:** para voltar à pista de linha branca: `linha_clara` true, `limiar_modo` "adaptativo",
`box_cheio_area_frac` 0,3 e `box_preenchido_frac` 0,6 (anotado em `visao._competicao`). Se o box da pista nova for
preenchido (preto), o limiar local o ignora: testar com `--ajuste visao.limiar_modo=adaptativo
--ajuste visao.box_cheio_area_frac=0.3`. 235 testes, sem mudança.

### D-084 — A câmera não perde a linha no U; busca aceita a linha parada numa faixa; rótulo da direção
*05/12/2026 · aceita*
**Contexto:** teste das 17:55 (D-082), 59 s, 6 perdas, terminou fora da pista. (1) Num U para a esquerda (fotos
0034–0037, 16,5 s) a linha de perto já ia para a borda esquerda (−0,47 a −0,66) e a faixa de longe pegou o topo do U
(+0,21 a +0,33). Com o peso maior no longe (D-082), o robô virou para a direita, a linha saiu pela esquerda e a busca
(para a direita, último lado visto) achou o outro braço do U, no sentido contrário. (2) Em 23,4 s e 48,5 s o giro de
busca para a esquerda travou: a linha ficou **parada** numa faixa só (−0,41 e −0,53) por 0,9 s e não valia (readquirir
exige 2 faixas). Na segunda vez a busca inverteu para a direita e pegou uma faixa na borda direita da imagem que não
era a pista (fotos 0103–0104); o robô saiu da pista. (3) O rótulo "Direcao" vinha só do ponto de perto: na foto 0009
"RETO" e na 0011 "ESQUERDA" com o robô virando para a direita pelo ponto de longe.
**Decisão:**
- `controle.frente_corta_de` (competição 0,35) e `frente_corta_ate` (0,6): com a linha de perto além de 0,35 e a de
  longe do **outro** lado, o peso de longe cai linearmente até 0 em 0,6. Primeiro a câmera não perde a linha; quando
  ela volta para o meio, o ponto de longe volta a valer inteiro. Nos logs das 17:17, 17:39 e 17:55 isso muda 21 de
  7.324 quadros seguindo (7 deles antes da perda do U).
- `controle.readquirir_uma_faixa_quadros` (competição 12 ≈ 0,2 s) e `readquirir_uma_faixa_var` (0,05): girando, a
  linha do lado do giro numa faixa só vale se ficar parada (variação ≤ 0,05 por quadro) por 12 quadros seguidos.
  Ponto que pula entre dois trechos (16:36: +0,45/+0,86) não vale.
- O rótulo na tela, seguindo, mostra para onde o robô vira (`u`, perto + longe), não só o ponto de perto.
- Subir o retângulo de visão (`inicio_roi`) **não** muda agora: as duas falhas vieram de ver coisa demais (o outro
  braço do U, a faixa na borda), não de menos. Mudar `n_faixas` descarta o `alinhamento.json`, e faixas mais altas
  mudam onde a borda do box é vista. Para experimentar: `--ajuste visao.inicio_roi=0.38`.
**Verificação:** reproduzindo o log das 17:55 no controle novo: em 16,55 s ele continua virando à esquerda
(E 0,14/D 0,38 em vez de E 0,27/D 0,25); em 23,7 s e 48,7 s volta a SEGUINDO com a linha em −0,41/−0,53 em vez de
continuar buscando (e, na 2ª, de inverter para a borda direita). Na volta das 16:36, onde o robô parou por "linha
perdida" com a linha à vista, ele a pegaria em 19,2 s.
**Consequências:** 3 testes novos (238). Valores neutros em casa (`testes/sintetico.py`).

### D-085 — Pista de linha preta: box preto preenchido e trancos nos degraus
*05/12/2026 · aceita*
**Contexto:** 1ª volta na pista com as cores do regulamento (D-083/D-084, `20261204_182216.csv`): volta completa em
~65 s, mas (1) não parou no box, um **quadrado preto preenchido** com uma etiqueta branca. O limiar local compara cada
ponto com o chão ao redor; no meio de um quadrado preto grande o "ao redor" também é preto, e só a borda do box
aparecia na máscara (fotos 0133 e 0144). Chegando, essa borda virou "linha": em 64,6 s o ponto de longe foi para
+0,43, o robô virou para a direita e começou a girar no próprio eixo (as fotos seguintes, 0134–0157, são o box visto
de novo no giro). (2) A pista é feita de blocos com degraus entre eles: o robô travou 5 vezes (0,7 a 4,8 s), mandando
virar (E 0,10/D 0,70) com a força extra no máximo (E 0,60/D 1,00), com a imagem parada (fotos 0007–0023), e só voltou a
andar com um tapinha. O destravar desistia ("força extra não fez o encoder andar"), como se o encoder estivesse solto.
Bateria a 10,9–11,0 V (~22 %). (3) Bug da D-082: a condição de tempo mínimo do box cheio tinha ido parar dentro de um
comentário.
**Decisão:**
- `visao.box_escuro_rel` (pista de linha preta 0,45): o box cheio é medido numa máscara própria de **preto absoluto**
  (abaixo de 0,45 × o branco da ROI; fotos: chão 110–120, linha ~50, box 31–45), com `box_escuro_solidez` 0,85 (a
  etiqueta fura a mancha) e `box_cheio_area_frac` 0,45. Ponto de "linha" a até `box_escuro_borda_px` (12) da mancha
  (com a largura do trecho, em toda a altura da faixa) é a borda do box, não linha (`n_na_mancha`): não impede o box
  cheio nem cancela o box depois de entrar (a borda da etiqueta).
- `controle.destravar_tranco_s` (0,15): mandando virar (|E − D| ≥ 0,2), com a força extra no máximo e a imagem
  parada (perto e longe variando ≤ 0,04 em 0,5 s), é trava de verdade: não desiste e, a cada 0,5 s, manda as duas
  rodas a 1,0 por 0,15 s. Numa reta a imagem também fica igual andando: aí vale a regra de antes.
- A condição de tempo mínimo do box cheio volta a valer.
**Verificação:** nas 172 fotos de 18:22, o box cheio aparece em 0133 (a chegada), 0134, 0145, 0152 e 0157 (o giro no
box) e em 0159 (carregando o robô; tem linha à vista e o controle ignora); em nenhuma das 132 fotos da volta antes do box.
Reproduzindo os logs no controle: os trancos acontecem só dentro das 5 travadas de 18:22 e nenhuma vez em 17:55.
**Consequências:** 4 testes novos (242). Valores neutros em casa (`testes/sintetico.py`).

### D-086 — Box preto de 23,9 × 17,5 cm: anda 17 cm depois de reconhecê-lo
*05/12/2026 · aceita*
**Contexto:** `20261204_204044.csv`: volta perfeita; o box preto (D-085) foi reconhecido (52,73 s, AVANCANDO, foto
0113), mas o robô passou do box e a equipe o segurou antes de cair (fotos 0114–0116; as mãos viraram "linha" e o box
foi cancelado como falso). O box daqui tem 23,9 cm de largura e só 17,5 cm de profundidade, e logo depois dele não há
pista. `box_cheio_cm` era 25, a conta para o box branco de 27 cm (borda na borda de baixo da imagem, ~14 cm do eixo,
+ 10,75). Na foto 0111, pouco antes do reconhecimento, a borda de entrada já está na borda de baixo da imagem; entre o
1º quadro do box (52,66 s) e a confirmação (3 quadros) o encoder andou ~5 cm (parte girando).
**Decisão:** `controle.box_cheio_cm` 17 no `config.json`: borda a ~10–12 cm à frente quando a contagem começa; eixo a
5,5 cm da traseira e robô de 16,5 cm, então a meta é o eixo 6 cm depois da borda (folga de 0,5 cm na frente e atrás).
Sem mudança de código.
**Consequências:** com 1 cm de folga na profundidade, o ponto de parada precisa ser medido na pista: parou antes,
aumente; passou, diminua (`--ajuste controle.box_cheio_cm=...`). Testes em casa continuam com 25.

### D-087 — Mais velocidade nas retas e menos freio com erro pequeno (passo 1)
*05/12/2026 · aceita*
**Contexto:** `20261204_205819.csv` (código e7139f7): volta completa até o box em 49,5 s, ~2095 cm (média 42 cm/s).
A equipe apontou três retas lentas. Fotos 40–47 (~19,5–23,0 s): 29 cm/s, v média 0,40, reta confirmada em 15 % dos
quadros, severidade mediana 0,16 (p90 0,31). Fotos 68–73 (~30,7–33,2 s): 53 cm/s, v 0,54, 56 %. Fotos 83–93, a maior
reta (~38,2–43,2 s): 58 cm/s, v 0,41, só 6 %. Nas fotos 84–90 a linha é reta, mas fica parada a 0,10–0,15 à esquerda
do centro nas duas faixas (erro e erro de longe ≈ −0,12): a severidade (~0,12–0,15) passava de `reta_sev` 0,12, a
reta não era confirmada e a velocidade caía para 0,5 − 0,24·0,14/0,4 ≈ 0,41.
**Decisão:** no `config.json`: `v_max` 0,5 → 0,55, `severidade_max` 0,4 → 0,5 (a velocidade cai menos com erro
pequeno e a freada na curva fica mais curta) e `reta_sev` 0,12 → 0,16 (a reta com a linha um pouco fora do centro
passa a valer como reta, até `v_reta` 0,7). Sem mudança de código. Reproduzindo o log com o controlador (malha aberta:
os erros são os do log), v média por trecho:

| Passo | Ajustes | 40–47 | 68–73 | 83–93 | volta |
|---|---|---|---|---|---|
| atual | — | 0,40 (reta 15 %) | 0,54 (56 %) | 0,41 (6 %) | 0,34 |
| 1 (este) | v_max 0,55, severidade_max 0,5, reta_sev 0,16 | 0,46 (24 %) | 0,59 (75 %) | 0,49 (26 %) | 0,38 |
| 2 | + v_max 0,6, severidade_max 0,6, reta_sev 0,18, v_reta 0,8 | 0,53 (32 %) | 0,70 (86 %) | 0,57 (41 %) | 0,43 |
| 3 | + v_max 0,65, severidade_max 0,7, reta_sev 0,2, v_reta 0,9, roda_fora_max 0,8 | 0,62 (43 %) | 0,79 (86 %) | 0,68 (62 %) | 0,49 |

**Consequências:** a conta não mostra como o robô reage (mais rápido, os erros crescem); por isso os passos 2 e 3
ficam para `--ajuste` na pista e só vão para o `config.json` depois de uma volta sem perder a linha. Numa curva com
severidade 0,4 a velocidade sobe de 0,26 para 0,32 (passo 1). Se perder a linha na entrada das curvas, volte
`severidade_max`; se sair na reta, volte `v_reta`/`reta_sev`. Testes em casa usam os mesmos valores (242 passam).

### D-088 — Jetson lenta: menos correção e velocidade quando os quadros atrasam
*05/12/2026 · aceita*
**Contexto:** duas voltas com a D-087 (passo 1). `20261204_211339.csv`: perdeu a linha com 468 cm. `20261204_211906.csv`
(Jetson ligada havia ~2 min): ziguezague de uma borda a outra da linha (u de +0,45 a −0,45 a cada ~0,3 s, de 6 a 19 s),
o robô perdeu a linha e girou no próprio eixo; parou como "box" aos 23 s (899 cm). A equipe: "muito mais brusco nas
curvas; nas retas vai para a esquerda e para a direita até perder a linha; estava melhor antes". Nas duas, a Jetson
processou cada quadro em 19 ms (mediana; 8 ms às 20:58) e os quadros vinham a cada 24,6 ms (16,5 ms às 20:58), com
buracos de 50–180 ms (p90 52 ms); já no AGUARDANDO, com o robô parado (fps caindo de 60 para 20–45). Não é o código
(mesmo commit, mesma imagem) nem o modo de energia (5 W em todas as voltas). O ziguezague aconteceu com v em `v_min`
(0,26), onde o passo 1 não muda nada: a causa é o atraso. Simulação (robô de duas rodas, câmera com 4 faixas e
`controle.py` de verdade; intervalos e tempos de processamento tirados dos logs): com os quadros das 20:58 o robô segue
liso com o código antigo e com o passo 1; com os quadros das 21:19 os dois ziguezagueiam (55–66 inversões de u) e saem
da linha, como na pista.
**Decisão:** o controlador mede o intervalo médio entre quadros (média móvel, inclusive esperando a largada; pausa
maior que 0,5 s não conta). Acima de `controle.quadro_ref_s` (0,0185 s no `config.json`), a correção u e a velocidade
acima de `v_min` são multiplicadas por `quadro_ref_s / intervalo`, no mínimo `quadro_fator_min` 0,5 (`v_min` não muda:
precisa dela para os degraus). Na simulação com os quadros das 21:19: 66 → 5 inversões, 119 → 12 quadros fora da linha,
desvio máximo 23 → 13 cm. Nas voltas boas (18:22, 20:40, 20:58) o fator fica em 1,0 (mínimo 0,84–0,93 por instantes);
nas das 21:13 e 21:19 fica em 0,50–0,66. A tela mostra "LENTA ×0,66" e o terminal avisa a cada 5 s. O
`make diagnostico` passa a gravar os processos que mais usam CPU em `sistema.txt`. O passo 1 da D-087 continua (não
deu para avaliá-lo: a Jetson estava lenta). Cópia do código da volta boa de 20:58 (e7139f7) na branch
`claude/backup-volta-2058`.
**Consequências:** com a Jetson lenta o robô fica mais lento, mas não deve mais ziguezaguear. A causa da lentidão
ainda não é conhecida (às 21:20 havia 3 sessões abertas e carga 4,7 com 3 min de ligada): o aviso aponta para fechar
outros programas ou esperar a Jetson terminar de ligar. Testes em casa sem a D-088 (`quadro_ref_s` 0); 3 testes novos
(245).

### D-089 — Velocidade, passo 2
*05/12/2026 · aceita*
**Contexto:** `20261204_213020.csv` (código cc03600: passo 1 da D-087 + D-088): "a volta foi boa" (equipe). Box em
44,8 s e 2107 cm (49,5 s às 20:58 com o código antigo), 3 buscas curtas, 60 fps durante a volta (fator da D-088 em
1,0; só esperando a largada caiu a 36–39 fps por instantes). v mediana 0,31: a maior parte do tempo é curva, a 0,26–0,35.
Reprodução do log com o controlador (malha aberta), v média com severidade < 0,15 / ≥ 0,15 / volta: passo 1
0,50 / 0,30 / 0,36; passo 2 0,58 / 0,32 / 0,41; passo 2 com `v_min` 0,30: 0,59 / 0,36 / 0,43; passo 3 0,65 / 0,36 / 0,45.
Na simulação da D-088 com os quadros a 60 fps, nenhum passo ziguezagueia (o modelo é simples: não mostra patinar nem o
limite real de curva).
**Decisão:** passo 2 no `config.json`: `v_max` 0,6, `severidade_max` 0,6, `reta_sev` 0,18, `v_reta` 0,8. `v_min` 0,30
(mais rápido nas curvas, onde está a maior parte do tempo) e o passo 3 ficam para `--ajuste`. O aviso "JETSON LENTA"
só vale depois de 120 quadros (ao abrir, a média ainda não tinha assentado e mostrava "2325 fps").
**Consequências:** se ficar brusco nas curvas ou sair na entrada delas, volte `severidade_max` 0,5; se ziguezaguear na
reta, volte `v_reta` 0,7. O código da volta de 21:30 é o cc03600.

### D-090 — Velocidade, passo 3 (volta mais rápida de 04/12)
*05/12/2026 · aceita*
**Contexto:** três voltas com o código d1cc102 (passo 2 da D-089), todas até o box: "os 3 deram certo, o robô foi até o
final da pista" (equipe). `20261204_213535.csv` (passo 2): box em 38,8 s, 2174 cm. `20261204_213808.csv` (passo 2 +
`v_min` 0,30): 38,7 s, 2182 cm. `20261204_214002.csv` (passo 3: `v_max` 0,65, `severidade_max` 0,7, `reta_sev` 0,2,
`v_reta` 0,9, `roda_fora_max` 0,8, por `--ajuste`): **35,0 s**, 2236 cm. As três a 60 fps (16,4–16,5 ms entre quadros), 5
buscas cada, bateria 11,7–11,6 V. Evolução do dia: 49,5 s (20:58, código antigo) → 44,8 s (passo 1) → 38,8 s → 35,0 s.
**Decisão:** o passo 3 vai para o `config.json` (`v_min` continua 0,26): é o código de partida dos testes de 05/12,
salvo também na branch `claude/backup-volta-2140`. Dois testes antigos usavam um erro de 0,6 como "curva no máximo"
(com `severidade_max` 0,7 já não é): premissas ajustadas, sem mudar o que verificam (245 testes).
**Consequências:** a primeira volta de 05/12 é com este código, sem `--ajuste`, para comparar com os 35,0 s.

### D-091 — Curva fechada no fim da reta longa: reta mais lenta e freio da roda de fora (opcional)
*05/12/2026 · aceita*
**Contexto:** 05/12 cedo, bateria cheia (12,2–12,4 V), código 88ccb3e/3528bee (passo 3). A Jetson ligou sem internet
e o relógio voltou para 04/12 ~21:43: os logs de hoje têm nomes de 04/12 21:46–21:50 (o `puxar` e o `make decisoes`
pegaram o arquivo errado até o relógio ser acertado). `20261204_215023.csv` (sem `--ajuste`, 2 largadas): no fim da
reta longa (~930–970 cm, reta confirmada, encoder ~100 cm/s), a curva fechada para a direita aparece na faixa de longe
~0,1 s antes de a linha sair pela borda (fotos 0035, 0094); a busca girou ~0,75 s em volta da roda direita freada
(encoder +60 cm) e pegou outro trecho da pista, no sentido contrário (fotos 0038, 0097). `20261204_214604.csv`
(`v_reta` 0,8): o mesmo, a 89 cm/s. `20261204_214747.csv` (`v_reta` 0,75 + `roda_fora_max` 0,7): volta completa,
box em 37,7 s, 2219 cm; mas perdeu a linha na mesma curva (83 cm/s, 0,92 s de busca) e em mais 3 saídas de reta (até
99 cm/s), e a busca acertou. A curva fazia o robô perder a linha em todas as voltas de 04/12, até com o código antigo
(68–80 cm/s, buscas de ~0,5 s): o que muda com a velocidade é o embalo depois de perder a linha. Não é a bateria: a
velocidade nessa curva foi a mesma de 04/12 (97–100 contra 99 cm/s). A roda esquerda não dá ré, então a busca não gira
no lugar. Com a de dentro freada, a roda de fora a 0,7–0,8 continua empurrando o robô.
**Decisão:** o `config.json` passa ao teste que completou: `v_reta` 0,75, `roda_fora_max` 0,7 (resto do passo 3).
Opção nova, desligada (`controle.fora_saida_reta_s` 0; testar com 0,5 por `--ajuste`): até `fora_saida_reta_s`
depois da última reta confirmada, virando forte (roda de dentro freada), a roda de fora fica em no máximo
`fora_saida_reta_max` 0,45: as duas rodas abaixo da velocidade real freiam o robô. Repetindo os logs, ela age só nas
saídas de reta com curva fechada (925–963, 1163–1186, 1403–1423 cm: onde o robô perdeu a linha) e mais 3–4 pontos,
~100 quadros por volta (~1,7 s). 2 testes novos; premissa de 1 teste ajustada (`v_reta` 0,75 com `v_max` 0,65). 247 testes.
**Consequências:** testar a opção na pista: se a busca nessas curvas ficar curta ou sumir, ela vai para o
`config.json` e dá para voltar a `v_reta` 0,9. Depois de ligar a Jetson sem internet, acertar o relógio antes de
rodar (senão os arquivos novos ficam com nome e data mais antigos que os de ontem).

### D-092 — Freio da roda de fora também pela velocidade do encoder (opcional)
*05/12/2026 · aceita*
**Contexto:** código f55c1d2. `20261205_075401.csv` (`--ajuste controle.fora_saida_reta_s=0.5`): "foi bom" (equipe),
box em 36,6 s e 2244 cm; ainda perdeu a linha na curva do fim da reta longa (947 cm, 79 cm/s, 0,93 s de busca) e a
busca acertou. `20261205_075658.csv` (+ `v_reta` 0,9, `roda_fora_max` 0,8): perdeu a linha ali a 103 cm/s e voltou
por outro trecho (fotos 0033–0036), parou com 1278 cm. A equipe: "talvez ele não esteja fazendo as curvas do jeito
que eu falei, da câmera não sair da linha". Quadro a quadro (16,3–16,85 s da primeira): antes da curva fechada para a
direita há uma curvinha para a esquerda (u até −0,22), a reta não estava confirmada e o freio da D-091 não agiu. A
curva aparece na faixa de longe em 16,72 s (+0,55); a partir daí o comando já é o giro máximo (E 0,70 / D 0,00,
`giro_max` e `roda_fora_max`) e em 0,1 s (~7 cm) a linha sai pela borda direita. Ou seja: o controle não deixou de
seguir a linha; nessa velocidade o robô não tem como virar a tempo.
**Decisão:** `fora_saida_reta_s` 0,5 passa a valer no `config.json` (a volta com ela completou). Opção nova
`controle.fora_saida_cm_s` (desligada; testar com 70): o freio da roda de fora vale também até 0,5 s depois de o robô
andar quase reto (as duas rodas ≥ 0,2) acima dessa velocidade pelo encoder (média de ~0,1 s). Repetindo os logs ela
age na entrada de quase toda curva fechada vinda de trecho rápido (~15–18 por volta, ~6–8 s), inclusive na curva do
fim da reta longa. 1 teste novo; o caso "sem freio" do teste da D-091 desliga a opção explicitamente (248 testes).
**Consequências:** se mesmo assim a linha sair nessa curva, o que resta é ver a curva antes (`visao.inicio_roi` mais
alto, que já trouxe trechos vizinhos para a imagem) ou chegar mais devagar nos trechos rápidos (`v_max`/`v_reta`).


### D-093 — Ver a curva fechada acima da área analisada (antecipação, opcional)
*05/12/2026 · aceita*
**Contexto:** com o freio da roda de fora (D-092, 7124354) o robô continuou errando a curva fechada para a direita do
fim da reta longa (~930–970 cm), e a equipe pediu para voltar ao código mais rápido de 04/12 (passo 3, 88ccb3e, 35,0 s)
e atacar essa curva. Pelas fotos, a curva só entra na área analisada (`inicio_roi` 0,45) ~0,1 s antes de a linha sair
pela borda; nesse ponto o comando já é o giro máximo e não há o que corrigir. Acima da área, porém, a curva já aparece:
na foto 0033 das 07:56 a linha, seguida para cima a partir das duas faixas de cima, está a 0,34 do centro, contra
0,00–0,08 nas retas. Subir a `inicio_roi` já tinha trazido trechos vizinhos para a imagem (o rumo passaria a seguir
outra coisa).
**Decisão:** `config.json` volta aos valores do passo 3 (`v_reta` 0,9, `roda_fora_max` 0,8; freio da roda de fora
desligado: `fora_saida_reta_s` 0): o comportamento é o de 88ccb3e (cópia também na branch `claude/backup-volta-2140`).
Opção nova, desligada: `visao.antecipa_de` (testar com 0,25) analisa a faixa entre essa altura e a `inicio_roi`, em
`antecipa_faixas` 3 pedaços, procurando a linha perto de onde a direção das duas faixas de cima da área diz que ela
estaria (janela `antecipa_janela_frac` 0,15 da largura); o resultado `antecipa` (−1..1) é onde a linha está mais longe,
ou ±1 se ela sai pelo lado. `controle.antecipa_peso` (testar com 1,0): a severidade passa a ser no mínimo
`antecipa_peso × |antecipa|`, ou seja, o robô só **freia** antes da curva; o rumo continua sendo o da área analisada,
então trecho vizinho visto lá em cima não puxa o robô. Linha só nas faixas de baixo (ou só uma faixa válida): nada
muda. Custo: +0,2 ms por quadro no PC (~1–2 ms estimado na Jetson). Coluna `antecipa` no log e na tela. 5 testes
novos (253).
**Consequências:** curvas suaves também ficam um pouco mais lentas (a linha sai da faixa de cima pelo lado e vale ±1);
se a volta ficar lenta demais, `antecipa_peso` menor (0,6) só freia de verdade quando a linha sai pelo lado. Se o robô
frear em reta, olhar a coluna `antecipa` no log.

### D-094 — Duas tomadas pelo botão: tudo ou nada, depois a segura
*05/12/2026 · aceita*
**Contexto:** na competição a equipe tem 2 tomadas e não pode mudar o código na hora. A volta segura de hoje é a de
37,7 s (88ccb3e com `v_reta` 0,75 e `roda_fora_max` 0,7; o commit f55c1d2 tem esse config, cópia na branch
`claude/backup-volta-3770`). O U fechado para a direita do fim da reta longa fez o robô perder a linha em todas as
voltas (06_testes, competição 19–32): ele só entra na área analisada ~0,1 s antes de sair pela borda, com o comando já
no giro máximo (E 0,80 / D 0,00). Nem 60 fps (medido: 59,6 fps, 8 ms), nem a antecipação (D-093), nem a busca só
do lado do giro (`busca_borda_s` 1,0) resolveram. A equipe: "exagere nas curvas, desacelere a roda de dentro e
acelere a de fora"; "a curva ainda tá passando, se fechar mais chega lá". O melhor tempo dos outros carros: 28 s.
**Decisão:** `seguir_linha.py --tomada1 SECAO.CHAVE=VALOR` (repetível) vale só na 1ª largada; da 2ª em diante
(botão de novo) vale o `config.json` (+ `--ajuste`), com controle e visão novos. `make competicao` liga isso com a
tomada 1 "tudo ou nada": `v_reta` 0,9 (velocidades da volta de 35,0 s), `giro_max` 0,75, `roda_fora_max` 1,0 (a de
fora vai a 1,0 na curva fechada), `roda_dentro_min` −0,3 com `re_so_direita` (opção nova: a roda de dentro dá ré
até −0,3, só a direita; numa curva para a esquerda a esquerda continua em 0, freio, porque não dá ré: D-066), e a
busca começa forte (`v_busca` 0,8, `busca_v_max` 1,0: antes a roda de fora caía de 0,8 para 0,40 bem quando a
linha sumia no U). O `config.json` volta à tomada 2 (37,7 s). Retas e curvas leves não mudam na tomada 1: só o
limite da curva fechada. Na simulação (simlat com um U de raio 9 cm depois de uma reta de 2,5 m): linha perdida por
14 quadros contra 22, sem ziguezague. 6 testes novos (259).
**Consequências:** a tomada 1 nunca foi à pista com a ré da roda direita (a direita não tem encoder: não se sabe se
ela dá ré de verdade). Se o robô for dado à largada sem querer (teste antes da prova), a próxima largada já é a
tomada 2: reinicie o programa para voltar à tomada 1. 28 s não é realista com este robô hoje: a volta mais rápida
foi 35,0 s, com ~100 cm/s nas retas, e o U já se perde nessa velocidade.

### D-095 — Tomada 1 pelos dados do U: freia virando, retas da volta de 36,6 s
*05/12/2026 · aceita*
**Contexto:** a equipe compara a volta de 35,0 s (04/12 21:40) com as de hoje. As decisões são as mesmas: aquela volta
rodou d1cc102 com os 5 `--ajuste` do passo 3, o mesmo controle de 88ccb3e (entre os dois só mudaram config, docs e
testes); calibração e alinhamento iguais, 60 fps nos dois dias. Ela também perdeu a linha no U (0,87 s de busca), mas
ficou dentro do U: o outro braço passou pela esquerda da imagem (−0,34 → −0,97) e a continuação apareceu na direita
(+0,84). Hoje às 08:37 o robô passou além do U e o outro braço atravessou o meio da imagem (+0,34 → −0,14), aceito.
Em todas as perdas no U desde 04/12 21:30, pela velocidade (encoder, 0,3 s antes): busca certa a 79, 80, 99, 83, 79 e
75 cm/s; errada a 89, 100, 96, 89, 105 e 105 cm/s. Até ~83 cm/s acertou 6 de 6, acima de ~89 errou 6 de 7 (a volta de
35,0 s foi a exceção). A equipe: a tomada 2 é a segura e fica como está; na tomada 1, "tome as melhores decisões",
"algo realista", sem mais testes na pista.
**Decisão:** a tomada 1 do `make competicao` passa a ser: retas da volta de 36,6 s (`v_reta` 0,75 em vez de 0,9: a
0,9 o robô chega no U a ~100 cm/s), freio da D-091 (`fora_saida_reta_s` 0,5) e, na curva fechada, a de fora até 1,0
(`giro_max` 0,75, `roda_fora_max` 1,0) com a direita dando ré até −0,3 (`re_so_direita`). Saindo da reta no U o
comando fica E +0,45 / D −0,30 (antes E 0,80 / D 0,00): as duas rodas abaixo da velocidade do robô, ele perde o embalo
girando. Fora dessa janela, a de fora vai até 1,0 e a de dentro dá ré: gira mais rápido andando menos para a frente.
Na busca, a roda de fora começa em 0,8 (sobe até 1,0) e a direita dá ré (`busca_roda_dentro` −0,5): girando para a
direita ele gira quase no lugar, em vez de andar além do U; para a esquerda nada muda (a esquerda não dá ré). Com o
que a câmera viu às 08:37, a entrada no U fica E +0,45 / D −0,12 a −0,30 por 0,1 s e a busca E +0,80 / D −0,40. Na
simulação (U de raio 9 cm): linha perdida por 10 quadros (tomada 2: 22), sem ziguezague, mesmo tempo de volta.
1 teste novo (260).
**Consequências:** não foi à pista. Não se sabe se a roda direita dá ré de verdade (sem encoder): se não der, ela
fica parada e a tomada 1 vira a volta de 36,6 s com a de fora mais forte. Ganho de tempo esperado só nas curvas
fechadas e na busca; nas retas é a mesma velocidade da tomada 2.

### D-096 — Competição: tomada 1 com trecho lento antes do U; tomada 2 com o código exato de 37,7 s
*05/12/2026 · aceita (substitui a tomada 1 da D-095)*
**Contexto:** a equipe: "você conhece a pista também; nessa do tudo ou nada, enviesa se for ajudar" e "na segura
deixa o exato código que funcionou hoje, de 37,7 s". A regra de não decorar a pista era nossa (D-061); o regulamento
([01](01_regulamento.md)) não fala disso. Em 12 voltas desde 04/12 21:30, o U do fim da reta longa fez o robô perder
a linha entre 907 e 973 cm do encoder (esquerdo) desde a largada, depois de uma curva lenta (800–850 cm, 27–55 cm/s)
e de ~1 m de reta em que ele acelera até ~100 cm/s. Até ~83 cm/s a busca achou a continuação 6 de 6; acima de ~89,
errou 6 de 7 (D-095). Nas voltas com `v_reta` 0,9 todas as falhas fatais foram nesse U.
**Decisão:** `controle.zona_lenta_v`/`zona_lenta_de`/`zona_lenta_ate` (desligadas): entre essas distâncias desde a
largada, a velocidade fica em no máximo `zona_lenta_v`; o giro não muda. `make competicao` roda
`jetson/servico/competicao.sh`:
* Tomada 1 (tudo ou nada): este código com o controle da volta de 35,0 s (`v_reta` 0,9, `roda_fora_max` 0,8) e a zona
  lenta de 780 a 1060 cm em 0,40 (~65–70 cm/s; em reta, 0,25 deu ~51 cm/s e 0,55 ~84). `--uma-largada`: o programa
  termina quando essa largada acaba (parou ou desarmou). A ré na roda direita e as curvas mais fechadas da D-094/D-095
  ficam de fora: nunca foram à pista e mudariam todas as curvas que já funcionavam na volta de 35,0 s.
* Tomada 2 (segura): o código exato de 88ccb3e com `--ajuste controle.v_reta=0.75 --ajuste controle.roda_fora_max=0.7`
  (competição 21: 37,7 s), num `git worktree` em `~/Robocar-segura` (criado na 1ª vez e conferido a cada uso: commit e
  `jetson/` sem alterações), com a mesma `calibracao.json`/`alinhamento.json` e a mesma pasta `dados/` (link).
2 testes novos (262). O script foi rodado num clone com um `python3` falso: cria a cópia, liga os dados e chama as duas
tomadas na ordem; os parâmetros efetivos conferem (tomada 1 = 88ccb3e + zona lenta; tomada 2 = 88ccb3e + 2 ajustes).
**Consequências:** a zona depende da largada no mesmo lugar e de o encoder contar como nos testes (±35 cm entre
voltas; a zona cobre de 130 cm antes a 90 cm depois do U mais cedo/mais tarde). Uma busca para a direita antes do U
soma ~60–80 cm ao encoder (a roda esquerda é a de fora) e pode empurrar o U para perto do fim da zona. Ctrl+C para
tudo; reiniciar o `make competicao` volta para a tomada 1.

### D-097 — Tomada 1: curvas mais rápidas onde a linha tem folga (pista conhecida)
*05/12/2026 · aceita*
**Contexto:** a equipe: "a primeira tomada pode tentar melhorar ainda mais se você vai usar a pista decorada; é tudo
ou nada". Mapa de 4 voltas completas (35,0, 36,6, 37,7 e 39,2 s) por trechos de 100 cm do encoder: a pista é quase
toda curva (giro no limite em quase todos os trechos; retas só em 1300–1400 e 1700–1800 cm). A linha some sempre nos
mesmos pontos (1050–1100, 1130–1200, 1390–1430 e 1460–1510 cm) e a busca acerta sempre (0,2–0,6 s cada); o único
ponto fatal é o U (D-096). Folga da linha por trecho (|erro| de perto, máx/p95): 0–300 até 0,59/0,46; 300–400
0,99/0,80; 400–700 até 0,47/0,37; 700–800 0,98/0,71; 1600–2200 até 0,48/0,39.
**Decisão:** `controle.zonas_rapidas` ([[de, ate] ou [de, ate, v_min, severidade_max], ...] em cm do encoder): dentro
de uma zona, `v_min` e `severidade_max` ficam no mínimo esses valores. Na curva no limite nada muda (a roda de fora já
está em `roda_fora_max`, a de dentro em 0); as curvas moderadas ficam mais rápidas. Tomada 1: [0, 280] e [420, 680]
com 0,32/0,85 e [1600, 2100] (a maior folga) com 0,35/0,95; os trechos apertados (300–400, 700–800) e os das perdas
ficam como na volta de 35,0 s. Pelo log da volta de 35,0 s, a média das rodas sobe 7–12 % nessas zonas (~16,6 s da
volta): ~1,5 s a menos, menos ~0,5 s do trecho lento no U: ~34 s se nada mais mudar. 1 teste novo (263).
**Consequências:** não foi à pista. Curva mais rápida pode abrir e tirar a linha do meio; se isso acontecer, a busca
age como sempre. As zonas valem a partir da largada no mesmo lugar (±35 cm entre voltas).

### D-098 — Busca para onde a linha vai quando ela some atravessada
*05/12/2026 · proposta (branch `claude/tomada2-giro`; não foi à pista)*
**Contexto:** volta das 11:54 (356112a com o perfil tudo ou nada, 38,3 s). Na curva depois da reta de 1300–1400 cm
a linha some em todas as voltas: nas voltas boas, a 1ª busca é para a direita (acha a linha em +0,82 a +0,86) e,
perdendo de novo 0,25–0,4 s depois, a 2ª é para a esquerda (acha em −0,96 a −1,02). Às 11:54, readquirida em +0,75,
a linha atravessou a imagem e sumiu em 0,15 s com a faixa de perto em +0,14 e a de longe em −0,53 (inclinação
−0,68): a busca foi pelo lado da de perto (direita), deu a volta inteira (0,8 s), achou a linha na borda direita do
mesmo jeito e repetiu. Foram 6 ciclos, 6,5 s girando no mesmo lugar (fotos 0054–0083), até sair por acaso.
**Decisão:** `controle.busca_lado_longe` (desligado no padrão): seguindo, se a faixa de longe está do lado oposto
ao da de perto e mais longe do meio, com a de perto a até `busca_lado_longe_perto` (0,35) do meio, o lado da busca
é o da de longe, para onde a linha vai. Com a de perto na borda, a de longe do outro lado é o outro braço do U
(D-084) e vale a de perto, como antes.
**Consequências:** rodando o controle sobre os logs de 04 e 05/12: das 251 perdas de linha, muda o lado de 4: a das
11:54 (1542 cm) e 3 na pista de teste de 04/12 (uma delas achou a linha em 0,08 s, perto do meio). Nas voltas
completas de 32,8, 35,0, 36,6 e 37,7 s nada muda. Não foi à pista: se a busca para a esquerda não achar a linha, a
inversão da busca (D-073, 1,2 s) gira de volta. 3 testes novos (266).

### D-099 — Quanto mais rápido, mais alto ele olha (freia antes do grampo)
*05/12/2026 · proposta (branch `claude/antecipa-velocidade`; não foi à pista)*
**Contexto:** volta de 33,7 s das 12:20 (79d8b00). No fim da reta de 1330–1430 cm (~120 cm/s) vem um grampo para a
direita, e a linha some ali em todas as voltas de hoje (1424–1467 cm, 0,45–0,67 s de busca). Às 12:20 a curva entrou
na área analisada 0,2 s antes de a linha sumir e o robô freou em cima dela (fotos 0054–0060). A equipe propôs olhar
mais longe quanto mais rápido o robô está, para ver a curva e frear antes. Acima da área analisada, a linha seguida
para cima (D-093) já mostra o grampo: +0,56 a +1 nas sub-faixas de cima (09:40 foto 0049; 07:56 foto 0033), contra
0,02–0,22 nas fotos da reta de 09:40, 11:54, 12:12 e 12:20. A D-093 ligada na volta toda (08:24–08:29) deixou a volta
lenta (39,2 s) e piorou o U.
**Decisão:** a visão passa a devolver também o desvio da linha em cada sub-faixa acima da área analisada
(`antecipa_perfil`, de perto para longe). Opção nova, desligada: com a velocidade comum acima de
`controle.antecipa_v_de`, o maior |desvio| das sub-faixas, da primeira até a fração (v − de) / (ate − de) delas
(todas a partir de `antecipa_v_ate`), vezes `antecipa_v_peso` (1,0), entra na severidade. Só freia; o rumo continua o
da área analisada. `antecipa_v_zona` [de, ate] (cm do encoder) limita a um trecho. Para testar: `visao.antecipa_de`
0,02 e `antecipa_faixas` 6 (do topo da imagem até a área analisada); `antecipa_v_de` 0,66, logo acima de `v_max`
0,65, ou seja, só na reta confirmada a caminho de `v_reta`; `antecipa_v_ate` 0,85; zona [1250, 1480]. Assim o resto da
volta, o U incluído (zona lenta a 0,40), fica igual ao da volta de 33,7 s.
**Consequências:** tentei também reconhecer o trecho de volta do grampo, que aparece separado da linha no canto de
cima à direita 0,2 s antes (foto 0055 das 12:20). Ficou de fora: outras partes da pista aparecem do mesmo jeito no alto
da imagem e a borda escura do piso também. Sem ele, o grampo é visto quando a linha já vira acima da área analisada,
estimado em ~0,1 s antes de hoje (a 120 cm/s, ~12 cm a mais de freio). Na largada (foto 0006 das 12:20) a linha lá em
cima já mostra a 1ª curva (+0,71), por isso a zona. Custo: +0,12 ms por quadro no PC. Coluna `antecipa_v` no log.
6 testes novos (272). Se ainda perder a linha no grampo, a alternativa pela pista conhecida é um trecho lento antes
dele, como a zona lenta do U.
**Na pista (12:49):** as 6 sub-faixas custaram ~4 ms por quadro na Jetson (14,1 contra 10,0 ms), o robô rodou com
velocidade e correção x0,86–0,90 (D-088) e ziguezagueou na reta depois de uma busca; a D-099 não chegou a agir. Volta de
36,1 s. Fica desligada.

### D-100 — Volta mais rápida: roda de fora até 1,0 fora do U
*05/12/2026 · proposta (branch `claude/volta-rapida`; não foi à pista)*
**Contexto:** a equipe quer baixar de 30 s (melhor volta: 32,8 s às 09:40). Nessa volta o robô passou 12,3 dos 30,6 s
seguindo na virada no limite: roda de fora no teto `roda_fora_max` 0,8 e a de dentro em 0. Nessa virada a velocidade
comum não importa (a de fora fica em 2 × `giro_max`, cortada no teto), só o teto e o `giro_max`. O motor não está no
máximo em 0,8: na reta, com ~0,88, a roda esquerda faz ~120 cm/s, contra ~95 cm/s na virada. 76 % do tempo
seguindo é com a velocidade comum abaixo de 0,5 (curvas). O U do fim da reta longa (zona lenta, D-096) é o ponto que
invalida a volta e não pode mudar.
**Decisão:** opção nova `controle.zona_lenta_fora_max` (0 = desligada): no trecho lento, a roda de fora fica no máximo
nisso. Perfil otimista por `--ajuste`: `roda_fora_max` 1,0 e `giro_max` 0,5 (virada no limite em 1,0 / 0), com
`zona_lenta_fora_max` 0,8 (o U como antes); `v_max` 0,75 e `severidade_max` 0,8 (curvas moderadas); `v_reta` 1,0;
`box_cheio_cm` 13 (chega ao box mais rápido, saindo de uma curva). Sem a D-099.
**Consequências:** rodando o controle sobre os logs de 09:40 e 12:20, a média das rodas sobe 14–16 % fora do U e
1 % no U. Se a linha segurar como antes, a volta de 32,8 s iria a ~29 s; mais rápido, a câmera vê a curva mais tarde
em distância e o robô pode perder a linha mais vezes. 1 teste novo (273).

### D-101 — 2º round: mais rápido onde a linha nunca sumiu (pista conhecida)
*05/12/2026 · proposta (branch `claude/volta-rapida`; não foi à pista)*
**Contexto:** 1º round da competição com 356112a: 34,7 e 35,3 s (D-097). A equipe quer baixar ~8 s no 2º round, com
o código "enviesado" pela pista. Nas voltas boas de hoje a linha nunca sumiu de 0 a 780 cm nem de 1600 a 2280 cm; as
perdas ficam no U (977–1009 cm, entrada a 63–74 cm/s com a zona lenta, busca de ~0,7 s), na serpentina (1095–1300), no
grampo depois da reta (1424–1467) e logo depois dele (1526–1643). A virada no limite (de fora no teto, de dentro em 0)
é ~40 % do tempo seguindo (D-100).
**Decisão:** cada zona de `zonas_rapidas` aceita, opcionais, `v_max` e `roda_fora_max` da zona:
`[de, ate, v_min, severidade_max, v_max, roda_fora_max]`. Perfil "acelere mesmo" por `--ajuste`: o da D-100 (de fora
até 1,0 e `giro_max` 0,5 fora do U, `v_max` 0,75, `severidade_max` 0,8, `v_reta` 1,0, U com a de fora em 0,8 e a zona
lenta a 0,40 como antes, `box_cheio_cm` 13) e, nos trechos sem perdas, `[0, 280, 0,36, 0,95, 0,85]`,
`[420, 680, 0,36, 0,95, 0,85]`, `[1600, 2100, 0,40, 1,05, 0,9]`. Perfil do meio: tudo como no 1º round, mais
`giro_max` 0,5 e as mesmas zonas com `roda_fora_max` 1,0 só nelas.
**Consequências:** rodando o controle sobre o log do 1º round e da volta de 32,8 s, a média das rodas sobe 13–31 % fora
do U (1 % no U): ~5 s a menos se a linha segurar como antes (~3 s no perfil do meio). 8 s pediria ~35 % mais rápido em
todo lugar, inclusive no U e na serpentina, onde o robô já perde a linha: não é realista com este robô hoje. Mais
rápido, ele vê cada curva mais tarde em distância e deve perder a linha mais vezes. 1 teste novo (274).

### D-102 — Saída de curva para reta: acelera antes (pista conhecida)
*05/12/2026 · proposta (branch `claude/volta-rapida`; não foi à pista)*
**Contexto:** a equipe pediu a volta separada por trechos, adaptada pelo trecho mais rápido de cada um, "saindo bem
das curvas para acelerar nas retas". Em 15 voltas completas (04/12 21:35 até o 1º round), a soma dos melhores trechos dá
30,6 s (melhor volta: 32,8 s às 09:40; 1º round: 34,7 e 35,3 s). Na saída da última curva para a reta longa, a reta só
confirmava 0,35–0,81 s depois (0,58 s no 1º round), com a velocidade em ~0,55–0,6 enquanto isso; na reta antes do
grampo, 0,55–0,87 s, com a velocidade subindo devagar desde 0,3. O pico de severidade seguro (`sev_decai` 1,5/s) e a
confirmação da reta (`reta_confirma_s` 0,25 s) atrasavam a aceleração.
**Decisão:** opção `controle.saidas_reta` (`[[de, ate], ...]` cm do encoder; [] = desligada): nesses trechos a
severidade segura cai `saida_sev_decai` por s e a reta confirma em `saida_reta_confirma_s`. Perfil do 2º round: só na
saída para a reta longa, `[[1640, 1770]]`, 6,0/s e 0,1 s. Na reta antes do grampo ela não entra: ali o robô agora freia
(D-103).
**Consequências:** com a zona rápida de 1700–2100 com `v_max` 0,9 (D-101), o robô já sai da curva mais rápido; a D-102
soma pouco (~0,1 s na simulação). A aceleração continua limitada por `acel_max` 2,0/s (o chassi empina). 1 teste novo
(275).

### D-103 — Trecho lento no grampo depois da reta (pista conhecida)
*05/12/2026 · proposta (branch `claude/volta-rapida`; não foi à pista)*
**Contexto:** nas voltas de hoje, o grampo no fim da reta de 1325–1440 cm custa mais que qualquer outro trecho: a linha
sumiu em 7 de 8 voltas (busca de 0,45–1,95 s), chegando a ~90–130 cm/s, e em 6 delas o robô ainda perdeu a linha nas
curvas D-E-D (1540 cm, mais 0,3–2,2 s). No 1º round (13:30a) a reta confirmou em 1407 cm a 0,82, só freou em 1434 e
virou no limite em 1452: o embalo levou o robô para fora em 1464. A única volta que passou limpa (12:49) chegou a ~73
cm/s (velocidade 0,47): grampo + curvas D-E-D em 3,83 s, contra 4,63 e 4,71 s no 1º round. O pivô do grampo ficou entre
1406 e 1473 cm do encoder (12:12 é a volta com o encoder mais adiantado).
**Decisão:** opção `controle.zonas_lentas` (`[[de, ate, v], ...]`; [] = desligada), cada zona como a zona lenta do U.
Perfil do 2º round: `[[1355, 1500, 0.45]]`.
**Consequências:** a reta antes do grampo fica ~0,4 s mais lenta (simulação); sem a busca no grampo e nas curvas
seguintes, o ganho esperado é de ~0,8 s (1º round contra 12:49), e o robô sai da área onde mais perdeu a linha. Se o
encoder estiver muito adiantado, a zona começa antes e só deixa a reta mais lenta; se estiver atrasado, sobram ~50 cm
para frear. 1 teste novo (276).

**Perfil por trechos do 2º round** (D-097/D-101/D-102/D-103, sobre o comando do 1º round; cm do encoder):

| Trecho (cm) | Melhor (volta) | 1º round | Perfil | Simulação |
|---|---|---|---|---|
| 0–25 largada | 0,76 (08:26) | 0,80 | zona rápida 0,36 / 0,95 / `v_max` 0,85 / de fora 1,0 (0–280) | −0,07 |
| 25–225 S da largada | 2,70 (09:40) | 2,78 | idem | −0,57 |
| 225–300 curva E | 1,21 (07:54) | 1,44 | idem até 280; 280–420: 0,32 / 0,85 / 0,8 / 1,0 (nova) | −0,31 |
| 300–425 D-E | 2,08 (04/12 21:40) | 2,14 | idem | −0,49 |
| 425–550 curvas D | 1,48 (09:40) | 1,48 | 420–680: 0,36 / 0,95 / 0,85 / 1,0 | −0,33 |
| 550–700 E-D | 2,17 (12:20) | 2,28 | idem até 680; 680–780: 0,32 / 0,85 / 0,8 / 1,0 (nova) | −0,47 |
| 700–825 E-D | 1,87 (12:12) | 2,03 | idem até 780; depois zona lenta | −0,35 |
| 825–900 curva E | 1,47 (09:40) | 1,58 | zona lenta 0,4 (780–1060), de fora 0,8: como no 1º round | 0 |
| 900–975 reta antes do U | 0,86 (04/12 21:40) | 1,25 | idem | 0 |
| 975–1075 U | 1,04 (04/12 21:40) | 1,40 | idem | 0 |
| 1075–1325 serpentina | 2,53 + 1,32 | 4,21 | como no 1º round | 0 |
| 1325–1440 reta antes do grampo | 1,04 (12:12) | 1,30 | zona lenta 0,45 de 1355 a 1500 (D-103) | +0,41 |
| 1440–1550 grampo | 1,04 (04/12 21:40) | 1,73 | idem | (sem busca: ~−0,8 com o trecho seguinte) |
| 1550–1700 curvas D-E-D | 2,22 (12:49) | 2,90 | como no 1º round (0,35 / 0,95 a partir de 1600) | 0 |
| 1700–1830 reta longa | 1,10 (09:40) | 1,22 | saída da curva 1640–1770 (D-102); 1700–2100: 0,40 / 1,05 / 0,9 / 1,0; `v_reta` 1,0 | −0,21 |
| 1830–2100 curvas rápidas | 2,88 (09:40) | 3,08 | idem | −0,74 |
| 2100–2310 até o box | 2,88 (09:40) | 3,07 | 2100–2200: 0,32 / 0,85 / 0,8 / 1,0 (nova; acaba ~100 cm antes do box) | −0,40 |
| **Volta** | **ideal 30,6** | **34,7** | | **−3,6 (−4,4 sem busca no grampo)** |

Zona rápida: `[de, ate, v_min, severidade_max, v_max, roda_fora_max]`. Trechos pela distância normalizada (U em 985 cm,
box em 2300 cm); no 1º round o encoder bateu com ela a ±30 cm até o box. A simulação roda o controle sobre as
detecções gravadas de 5 voltas de hoje (09:40, 12:12, 12:20 e 1º round) e compara a média das rodas trecho a trecho;
não sabe se a linha segura mais rápido.
Também `giro_max` 0,5 (a virada no limite chega a 1,0 / 0 só onde a de fora vai a 1,0) e `box_cheio_cm` 14 como no
1º round. De 34,7 s, ~30–31 s se tudo segurar.

### D-104 — Busca pela memória: gira forte para o lado de sempre (pista conhecida)
*05/12/2026 · proposta (branch `claude/volta-rapida`; não foi à pista)*
**Contexto:** nas 8 voltas de hoje a linha sumiu sempre nos mesmos pontos e para o mesmo lado (distância acertada no U,
D-105): U 985 (direita, 0,62–0,77 s), serpentina 1103–1133 (esquerda, 0,20–0,47 s) e 1206–1227 (direita, ~0,6 s),
grampo 1432–1463 (direita, 0,45–0,68 s), depois dele 1526–1541 (esquerda), 1554–1598 (direita) e 1651–1691
(esquerda), 0,45–1,0 s cada. Foram 3,2 e 5,0 s de busca nas voltas do 1º round. Nessas perdas o robô virava no limite
(de fora 0,8, de dentro 0) e a busca *diminuía* o giro: a de fora caía para `v_busca` 0,40 e só voltava a ~0,75 em
~0,5 s pela rampa. No U ele girou 45 cm de encoder em 0,65 s (~69 cm/s); virando no limite a de fora anda ~115 cm/s.
**Decisão:** opções `controle.buscas_memoria` (`[[de, ate, lado], ...]`, lado 1 = direita, −1 = esquerda) e
`busca_memoria_v` (0 = desligada). Se a busca começa num desses trechos e a imagem manda girar para o mesmo lado, a de
fora fica em `busca_memoria_v` desde o início; se a imagem discordar, ou depois de inverter o lado
(`busca_inverter_s`), é a busca de sempre. O resto da busca (lado da borda, readquirir) não muda. Trechos do 2º round:
`[[950,1040,1],[1085,1160,-1],[1185,1290,1],[1415,1490,1],[1505,1547,-1],[1548,1610,1],[1630,1700,-1]]`, 0,8.
**Consequências:** rodando o controle sobre os logs de hoje, todas as perdas depois do U caem num trecho, do lado
certo; nas duas em que a imagem discordou (12:08) ficou a busca de sempre. O ângulo a girar é o mesmo; girando a 0,8
desde o início, cada busca deve durar ~40 % menos: ~1–1,3 s por volta na 1ª volta do 1º round. Girando mais rápido, a
linha pode passar da borda da imagem antes de ser vista (a ~115 cm/s são ~8° por quadro). 2 testes novos (278).

### D-105 — Encoder acertado no U (pista conhecida)
*05/12/2026 · proposta (branch `claude/volta-rapida`; não foi à pista)*
**Contexto:** o encoder soma a roda que mais andou, inclusive girando no lugar: as buscas somam distância sem o robô
andar. Até o U ele erra pouco (perda do U em 977–991 cm nas voltas boas de hoje; 1009 às 12:49); depois, ±30 cm no box.
O pivô do grampo ficou entre 1406 e 1473 cm do encoder; contando a partir da perda do U (985), entre 1442 e 1449 em 7
das 8 voltas (1414 às 12:12, com buscas curtas na serpentina).
**Decisão:** opção `controle.ancora_busca` (`[de, ate, cm]`; [] = desligada): na 1ª busca com a distância nessa janela,
ela passa a valer `cm` (as distâncias guardadas andam junto; uma vez por largada). Coluna `dist_pista` no log (a
`dist_cm` continua a do encoder). 2º round: `[950, 1040, 985]`.
**Consequências:** as zonas depois do U (grampo, saída para a reta longa, buscas da D-104) passam a errar ~±10 cm em vez
de ~±30: dá para frear mais perto do grampo. Se a 1ª busca da janela não for o U (uma perda antes dele a partir de 950
cm), a volta toda depois fica deslocada; hoje a 1ª perda nessa janela sempre foi o U. 2 testes novos (280).

### D-106 — Perfis de teste do 2º round: memória, limite e máximo
*05/12/2026 · proposta (branch `claude/volta-rapida`; não foi à pista)*
**Contexto:** a equipe, com a pista à frente: "vamos testar os limites" e "faça tudo que vai diminuir o tempo". Sem
código novo: perfis por `--ajuste` sobre D-097–D-105, do mais seguro ao mais rápido, para testar na ordem.
**Decisão:**
* **Teste 1 (memória):** o perfil por trechos (D-102/D-103) + busca pela memória a 0,8 (D-104) + âncora no U (D-105).
* **Teste 2 (limite):** o teste 1 + zona lenta do U de 870 (não 780) a 0,45 (entrada ~70–75 cm/s, abaixo dos ~83 da
  D-095), zona rápida 680–870, freio do grampo a partir de 1390 (não 1355; com a âncora, pivô em 1442–1449 em 7 de 8
  voltas) e busca pela memória a 1,0.
* **Máximo:** o teste 2 + roda de fora até 1,0 fora do U e do grampo (`roda_fora_max` 1,0, `zona_lenta_fora_max` 0,8:
  serpentina, curvas depois do grampo, fim da volta), `v_max` 0,75 e `severidade_max` 0,8 (D-100), zonas rápidas
  0,40 / 1,05 / 0,9 onde a linha nunca sumiu, e busca para a direita girando quase no lugar (`busca_roda_dentro` −0,5
  com `re_so_direita`: E 1,0 / D −0,5; para a esquerda E 0 / D 1,0, a esquerda não dá ré). Se a roda direita não der
  ré (nunca medido, sem encoder, D-095), ela fica parada e a busca é a do teste 2.
* **Tranquilo** (reserva, se o máximo falhar): o comando do 1º round + freio do grampo (D-103, 1355–1500 a 0,45, que
  tira a perda mais cara e a sequência de perdas depois dela) + saída para a reta longa (D-102) + `giro_max` 0,5 e, só
  nas zonas rápidas do 1º round (onde a linha nunca sumiu), `v_max` 0,8 e roda de fora até 1,0. U, serpentina,
  `v_reta` 0,9 e o resto da volta como no 1º round; sem busca pela memória nem âncora (acrescentar só se funcionarem no
  teste 1). Simulação: +1,5 s seguindo a linha (−0,45 s na reta antes do grampo) e ~0,8 s sem busca no grampo:
  ~32–33 s numa volta como as do 1º round.
**Ficou de fora:** virar antes do U pela memória: nas 8 voltas o robô já virava no limite 0,03–0,24 s antes de perder
a linha, e ela some pelo alto da imagem (erro 0,27–0,53), não pela borda; virar antes seria sem ver a curva, com o
risco de achar o outro braço do U (D-095), e a busca da D-104 já continua a virada na mesma força. Aceleração acima
de 2,0/s (o chassi empina a ~0,47 g, D-030), motor acima de 7,2 V (N20 de 6 V) e freio com ré (a câmera vê a curva
~20 cm antes; a D-103 freia pela posição).
**Consequências:** rodando o controle sobre 5 voltas de hoje, seguindo a linha: −3,5 s (teste 1), −4,4 s (teste 2),
−6,5 s (máximo) contra o 1º round; a busca pela memória deve tirar mais ~1,2 s (0,8) a ~1,5 s (1,0), e o grampo sem
busca ~0,8 s. A simulação não sabe se a linha segura mais rápido: quanto mais rápido, mais perdas, e o máximo
dificilmente chega aos ~26 s que essa soma daria.

### D-107 — Ziguezague na saída das curvas: mais derivativo (compensa o atraso)
*05/12/2026 · proposta (por `--ajuste`; não foi à pista)*
**Contexto:** no 2º round o perfil máximo (D-106) baixou só ~2 s: a equipe viu o robô saindo das curvas em
ziguezague (sem log dessa volta). Nos logs de hoje, o ziguezague é o robô passando do ponto: na saída do U (13:30a,
1036–1115 cm) a linha foi de +0,63 a −0,38 e +0,24 com a virada no limite para os dois lados, com perto e longe juntos
(é o robô que oscila, não a pista). Volta a volta isso se repete na saída do U, da serpentina (1280–1340) e nas curvas
rápidas (1940–2020). Ali a pista vista de longe varia 0,3–0,48 entre voltas (em 0–900 cm, 0,05–0,15): virar pela
memória nesses pontos viraria fora de hora. A causa é o atraso (câmera + processamento + motor, ~0,13 s): com
kp + k_frente ≈ 0,85, compensar 0,13 s pede kd ≈ 0,11, mais o atraso do filtro da derivada; o kd era 0,05.
**Decisão:** `controle.kd` 0,15 por `--ajuste` (máximo) e 0,12 (reserva). Sem código novo.
**Consequências:** no simulador cinemático (U de raio 9 cm, atraso e quadros de um log real), o perfil máximo foi de
19,4 s para 17,0–17,3 s com kd 0,15 (−11 %), com menos erro lateral (4,5–4,7 → 3,9–4,4 cm), e completou 3 de 3 (sem o
kd, 2 de 3); o do 1º round, −8 %. Rodando o controle sobre as detecções reais de 2 voltas, a direção não trepida (0–1
trocas bruscas de lado com kd 0,05 a 0,15; |Δu| médio por quadro 0,023 → 0,031). O simulador é grosseiro: o ganho
real deve ser menor.

### D-108 — Testes controlados: condição sorteada, robô sem cabo
*22/12/2026 · aceita (branch `claude/testes-controlados`; falta rodar no robô)*
**Contexto:** nos dados de 05/12 a zona lenta aparece junto com outras mudanças, bateria e piso: não dá para dizer quanto
do ganho no U é dela. Falta comparar condições na mesma pista, em ordem sorteada. A equipe tira o cabo e o monitor para o
robô correr, e o encoder direito está morto (a distância vem só da roda esquerda).
**Decisão:** `robocar/experimento.py` + `--experimento` no `seguir_linha.py`:
* Blocos com cada condição uma vez, em ordem sorteada (semente no arquivo). A tela não mostra a condição.
* Limite local e global usam a **mesma** regra (`zona_lenta_*`); só muda o trecho onde ela vale. Sem controle novo.
* O limite local começa 80 cm antes do U: nas 6 passagens de 05/12 com o comando caindo para 0,4, a velocidade ainda era
  ~80 cm/s 40 cm depois. O piloto confirma ou corrige esse valor.
* Só pelo botão, e só com a linha à vista e calibração feita ali há no máximo 2,5 s: o cabo sai longe da pista.
* Sem a ESP32 no USB, o lançador espera e avisa (`ESPERANDO A ESP32`), em vez de reabrir a câmera sem parar; se houver uma
  só `ttyUSB`, usa essa. Se ela emudece por 3 s, o programa fecha e reabre.
* Botão no começo = cancelada (repete a condição); depois disso conta, mesmo se o robô errar.
* Parâmetros congelados na 1ª largada; commit, calibração e bateria gravados em cada uma.
* Quadros crus na memória durante a corrida e gravados só depois de parar (gravar durante atrasa o laço).
* `servico/teste.sh` roda o programa solto do SSH. No `make carro`, com o cabo fora, a conexão expira em ~15 min [E] e o
  programa morre.
* `experimento.cadencia_hz` segura cada quadro entre a visão e o comando: aumenta intervalo e atraso juntos (D-088).
**Consequências:** 15 testes novos, com uma sessão inteira simulada (295). Sem `--experimento` nada muda no robô: em
910.902 quadros dos logs (dois perfis) e em 80 s do programa inteiro simulado, comandos idênticos aos do `20a14c1`.
Não mede a volta completa. Lado de saída do U só pelo vídeo externo.

## D-109 — Testes controlados: o fim da corrida não conta a procura pela linha

**Data:** 22/12/2026. **Contexto:** ensaio na pista (974c56a, 3 largadas pelo botão, sem cabo). O registro funcionou: 60
quadros/s, um quadro por linha do CSV, parada sozinha, contraste 71–75. Nas duas corridas no chão o robô passou o U, mas
a frente parou ~29 e ~52 cm depois da curva (vídeo, ±5 cm), antes do portão de saída (60 cm). A roda esquerda ainda
soma o que anda procurando a linha: 84 e 58 cm. O trecho de 345 cm acabava antes, e mais cedo quanto maior a perda.
**Decisão:** `fim_cm` desconta a distância feita em `BUSCANDO`, até 150 cm por corrida (`procura_cm` no evento `fim`);
o limite de tempo não muda. Nessas duas corridas a frente pararia ~110 cm depois da curva, antes do box (172 cm).
Vale igual para todas as condições e para a serpentina.
**Limites perto do U:** ficam como estão (começam a 84 cm). Um modelo simples do freio ajustado às duas corridas (erro
1,2 cm) prevê a mesma velocidade na entrada para local 0,45 e global 0,55, e para local 0,35 e global 0,45. É previsão:
o piloto mede.
**Consequências:** 1 teste novo (296). Comandos dos motores iguais fora do teste controlado.

## D-110 — Piloto do U: o que se mediu e o que muda no teste principal

**Data:** 22/12/2026. **Contexto:** `u_piloto` em 1f7bec1, 11 largadas filmadas de cima com o celular parado. A fita da
pista serviu de régua (erro ~1 cm): posição do robô quadro a quadro, junto com o log (diferença de 0,2–0,5 cm na reta).

| Corrida | Condição | Tempo até o U | Velocidade no começo do U | Resultado | Parou antes do box |
|---|---|---|---|---|---|
| 1 | local 0,45 | 2,66 s | 79 cm/s | passou | 24 cm |
| 2 | global 0,45 | 4,18 s | 78 cm/s | passou | 40 cm |
| 3 | local 0,65 | 2,48 s | 100 cm/s | passou | 15 cm |
| 4 | local 0,35 | 2,85 s | 74 cm/s | passou | 32 cm |
| 5 | sem limite | 2,36 s | 127 cm/s | **saiu da chapa, linha perdida** | — |
| 6 | global 0,55 | 3,48 s | 82 cm/s | passou | 35 cm |
| 7 | local 0,55 | 2,61 s | 85 cm/s | passou | 24 cm |
| 8 | global 0,45 | 4,38 s | 71 cm/s | passou | 40 cm |
| 9–11 | — | — | — | defeito: a roda direita não girou | — |

Uma corrida por condição (duas na global 0,45): serve para escolher o teste, não para concluir.
* **Largada:** a frente do robô ficou sempre na ponta da fita (228–230 cm), eixo a 181 cm do U e não 164. Passa a ser a marca.
* **Encoder:** marca 1,165 cm por cm real (1,158–1,173 nas 8). `pulsos_por_cm` 36 deveria ser ~42. Não se muda: todas as
  distâncias dos `config` estão nessa escala. Distâncias e velocidades em cm dos logs, inclusive os de 05/12, dividem
  por 1,165 para virar cm reais.
* **Fim da corrida** (D-109): parou 132–157 cm depois da curva, sempre depois do portão e antes do box.
* **Pares:** local 0,35 e global 0,45, e local 0,45 e global 0,55, chegam ao U com velocidades próximas.
**Decisão:** (1) `u` ganha local 0,75, entre a mais rápida que passou (100 cm/s) e a que falhou (127): 12 baterias de 8 = 96;
(2) sem passar de `cancelar_ate_cm` em 4 s, o robô para e a corrida vale `interrompida` (repete): é defeito, não a
condição, e as corridas boas passam ali em até 2,1 s; antes ele forçava os motores por 12 s; (3) serpentina: `fim_cm` de
295 para 325, porque na escala do encoder 295 acabava antes da última curva. O piloto não entra na análise.
**Consequências:** 1 teste novo (297). Comandos dos motores iguais fora do teste controlado.

## D-111 — Largadas travadas: o que os dados mostram e como contam

**Data:** 23/12/2026. **Contexto:** no piloto e na 1ª sessão do teste do U (35 largadas), 11 não saíram do lugar (piloto 9–11;
teste 9–15 e 24). A equipe conferiu: nenhum fio solto nem encostando. Logs e vídeos:
* **A roda direita não gira.** O robô vira para a direita em volta dela; só a esquerda empurra, nos trancos do destravar.
* **O comando chega e o motor quase não puxa corrente.** Direita comandada em média a 0,7–0,84 (até 1,0) de 1 a 3,9 s; no
  começo, a tensão da bateria cai 8 mV (1–15), contra 33 mV (13–48) nas 24 largadas boas e 19 mV com só a roda esquerda girando na procura.
  Motor preso por atrito ou peça encostando puxaria mais que girando, não menos.
* **Só saindo do zero.** Em 138 s já andando nas 24 corridas boas, nenhuma trava antes do fim ou da linha perdida. Fio
  solto falharia também em movimento.
* **Depois de 8 boas, nas 3 vezes** (com chance fixa por largada, coincidência de ~0,5 %). No teste, voltou depois de
  7 travadas (~2 min com o motor direito quase parado).
* **Passa por um meio-termo:** a 19 ficou parada 0,15 s e a 22, 0,7 s, com a direita subindo até 1,0; as duas saíram depois
  que a esquerda empurrou o robô um pouco. Vieram 5 e 2 largadas antes da 24.
* **Não depende da condição:** no teste, todas pararam antes de 20 cm do encoder; o limite local só começa em 84. Bateria, calibração
  e estado da ESP32 iguais aos das boas.
* **Não é novo:** 29/11, 30/11 e 03/12 (D-048, D-049, D-052) já tinham travas com PWM de 0,5 a 0,8: em 30/11 a bateria
  não caiu; em 29/11 e 03/12 o robô só saiu com empurrão.

**Revisão (23/12): era mau contato, e não calor; e o lado da placa abaixo estava errado. Ver D-113.**
**Causa: não provada.** O corte está entre a saída da ESP32 e o enrolamento do motor direito. Candidatos: (1) o módulo
DRV8833 do motor direito se protegendo no pico da partida, pior quente: explica a corrente baixa, só na partida, depois de várias
corridas, e a ajuda do empurrão (o motor já girando puxa menos); a folga calculada é pequena (2,4 A do módulo contra 1,9 A do
motor travado, [03](03_hardware.md)); (2) ponto morto nas escovas do motor direito: explica a partida, o empurrão e repetir
no mesmo lugar, mas não as 8 boas seguidas; (3) mau contato no caminho do motor direito que só abre quente.
**Decisão:**
* **Resfriar** (escolha da equipe, a partir da largada 25): ventilador fixo apontado para a marca de largada e pausa maior entre
  largadas. Até a 24 a pausa era de 12,5 s (mediana; 9–30): só 10 s não mudaria nada. Sem trava em 24 largadas seguidas, a
  hipótese do calor ganha força, sem separar ventilador de pausa. Vale igual para todas as condições: o sorteio é por bateria
  e a 3 começa já com ele. A pausa real sai do `eventos.jsonl`.
* **Se o resfriamento não bastar:** trocar os módulos U2 e U3 entre si (não há reserva), sem girar. Muda para a esquerda =
  módulo; continua na direita = motor ou ligação.
* **Na análise:** largada travada não é erro da condição. Informa-se quantas foram e repete-se a condição, pela regra escrita
  antes do teste (D-110). Linha perdida ou saída da pista conta sempre.
* **Tempo:** medido a partir de 25 cm do encoder, não da largada. Assim a 19 fica igual à outra da mesma condição (2,10 e
  2,12 s; da largada, 3,34 e 2,93). A 22 chegou mais rápida com a força extra do destravar (2,70 contra 3,23 s): corridas com
  a roda parada 0,15 s ou mais na largada ficam, e a comparação de tempo sai também sem elas.
**Consequências:** nada muda no código nem no `u` congelado. Regra de análise fixada com 16 de 96 corridas feitas.

## D-112 — Teste `posicao`: quanto a freada antes do U pode atrasar

**Data:** 23/12/2026. **Contexto:** o limite local depende de o robô saber onde está, e a distância vem de uma roda só. Um
encoder que conta a menos, ou uma roda que trava, faz a freada começar depois do ponto certo.
**Decisão:** teste novo, na mesma pista e com a mesma marca do `u`, para rodar **depois** dele e antes da serpentina. O limite
de 0,45 começa 0, 30, 60, 75 ou 90 cm reais depois do ponto certo (109 cm antes do U). 8 baterias de 5 = 40 corridas. Sem
código novo: só `zona_lenta_de` muda, e o atraso 0 é igual à `local_45` do `u`.
* **Por que esses atrasos:** um modelo simples do freio (o robô acelera com constante de 0,27 s e freia com 0,84 s), ajustado a
  23 corridas (erro médio 2,9 cm na posição; velocidade no U corrigida em +19 cm/s pelo vídeo), prevê no começo do U 80, 89,
  104, 113 e 123 cm/s. Com 15 e 45 cm daria 84 e 96: longe do limite, sem mostrar nada.
* **Previsão escrita antes:** até aqui passou a ~107 cm/s e falhou a ~118. Se isso valer, a freada aguenta 60 cm de atraso e
  falha com 90. Se falhar com menos, atrasar custa mais que a velocidade a mais.
* **Escala:** na pista de 05/12 o U ficava a ~845 cm reais da largada; 60 cm seriam 7 % de erro na distância.
* **Análise:** passou ou não pelo portão, velocidade no U pelo vídeo e tempo a partir de 25 cm do encoder. Travadas como na D-111.
* **Pode mudar** até a 1ª largada, com o resultado do `u`: velocidade da zona e atrasos.
**Consequências:** `posicao.json`; 1 teste novo (298). Nada muda no `u` nem nos comandos dos motores.

## D-113 — Mau contato no motor direito: onde soldar e quais corridas valem

**Data:** 23/12/2026. **Contexto:** 2ª sessão do `u` (18:06–18:21, bateria 12,30 → 11,98 V, com ventilador): 41 largadas, 21
travadas, 1 cancelada. Uma largada voltou a funcionar depois de a equipe mexer nos fios (a 64, depois de 16 travadas seguidas).
**O que muda na D-111:**
* **Não é calor.** As largadas 25 a 27 travaram com o robô parado havia 19 h e com ventilador. Pausa e ventilador saem.
* **Falta em movimento também.** Em 3 corridas (29, 34 e 47) o motor morreu depois do U: direita mandada a 0,75–1,0 e a
  imagem da câmera parada por 0,5 a 0,7 s.
* **Conclusão:** contato que abre e fecha no caminho do motor direito. Bate com os fios; a solda exata ainda não se sabe.
**Correção do lado:** a **roda direita** do robô está ligada no lado **esquerdo** da placa (`esp32.trocar_motores` true, D-045):
fios em **J10 "MOTOR E"**, módulo **U2**, alimentação **J2 "VM E"**, encoder em **J12**. A D-111 citava o lado direito (U3): errado. É o
mesmo motor cujo encoder nunca contou (os dois saem do mesmo motor).
**Por que está trocado (24/12):** a placa foi desenhada com o USB da ESP32 para **trás** e está montada com o USB para a
**frente**, ou seja, girada 180°. O lado "E" do desenho fica do lado direito do robô, e o "D" do esquerdo. Por isso
`trocar_motores` true está certo e **não deve ser mudado**.
**Reparo (24/12):** a equipe refez todas as soldas do motor direito (visto por trás), antes da largada 66. Falta conferir no robô.
**Encoder direito:** se ele voltar a contar depois da solda, a distância muda no meio do teste (o código usa o encoder que mais
contou). Nesse caso, soltar o J12 e seguir o `u` só com o esquerdo, como nas largadas anteriores.
**Ordem para procurar, com a bateria fora:** (1) ohmímetro entre M+ e M− do J10, mexendo um fio por vez: o motor dá poucos ohms e
não pode abrir; (2) J2 + e −, até os pinos VCC e GND do U2; (3) pinos do U2 no soquete. Refazer a solda onde abrir.
**Conferir depois:** rodas no ar, `make movimento OPCOES="--lados"` (largada no botão), que mostra lado, sentido e pulsos; depois
`make movimento OPCOES="--tempo 10 --giro 0"`, mexendo nos fios com as rodas girando.
**Quais corridas valem:** defeito em movimento = direita mandada a ≥ 0,5, com a esquerda a ≤ 0,2, e a imagem parada (diferença média
< 1,2 em 0,1 s) por ≥ 0,25 s. A regra não olha a condição. Nas 76 largadas do piloto e do teste ela marca as 32 travadas,
29, 34 e 47, e mais nenhuma. Foi escrita depois de ver os dados: o resultado sai com e sem essas 3.

| Condição | Válidas | Passaram | Tempo de 25 a 211 cm (s) | Defeito |
|---|---|---|---|---|
| sem limite | 5 | 0 | 1,40–1,56 (média 1,48) | — |
| local 0,75 | 4 | 4 | 1,56–1,60 (1,58) | — |
| local 0,65 | 4 | 4 | 1,68–1,75 (1,70) | — |
| local 0,55 | 3 | 3 | 1,81–1,85 (1,82) | 34 |
| local 0,45 | 5 | 5 | 1,78–1,95 (1,89) | — |
| local 0,35 | 3 | 3 | 2,10–2,12 (2,11) | 29 |
| global 0,55 | 4 | 4 | 2,28–2,42 (2,37) | 47 |
| global 0,45 | 4 | 4 | 2,63–3,23 (2,84) | — |

Nas 5 perdas da sem limite a roda direita funcionava: o robô passou do U, saiu da chapa e a busca virou o lado sem achar a fita.
**Vídeos:** a largada 28 foi um aperto duplo do botão (cancelada). Do 28 ao 64, o vídeo N é a largada N + 1.
**Daqui em diante:** o `u` para na largada 65 e o teste recomeça do zero como `u2` (D-114).
**Conferido em 24/12, com as rodas no ar:** lados e sentidos certos; roda esquerda 5930 pulsos em 2 s (antes 5000–6200). O encoder direito
continua em 0.
**Encoder direito:** em nenhuma das 65 largadas ele mudou 1 pulso sequer com a roda girando. Se só um canal (A ou B) estivesse solto, haveria
±1. Então falta alimentação (3,3 V entre + e −) ou o sensor está com defeito. Não faz falta: o código usa o esquerdo.
**Botão de largada (24/12):** um fio soltou, foi ressoldado e o contato ficou grudando (a ESP32 lia o botão preso por 3 s). Nova solda:
7 toques lidos, nenhum preso.
**Consequências:** nada muda no código.

## D-114 — Repetir o teste do U do zero depois do reparo (`u2`)

**Data:** 24/12/2026. **Contexto:** o `u` tem 32 corridas válidas de 96, 29 largadas travadas e 3 corridas estragadas pelo mau contato
(D-113). O motor direito foi ressoldado. Continuar daria um conjunto com duas condições de hardware; recomeçar custa ~35 corridas.
**Decisão:** novo teste `u2`, 12 baterias de 8 = 96, com os mesmos parâmetros, marca de largada e critérios do `u`; só o sorteio é novo.
Pasta própria (`dados/experimentos/u2/`): os dados do `u` não são tocados.
**Regras, fixadas antes da 1ª corrida do `u2`:**
* O resultado principal é o `u2`. O `u` é relatado ao lado, com todas as largadas, travadas e estragadas incluídas. Os dois não são somados.
* O motivo de recomeçar é o defeito do motor, não o resultado: nas corridas válidas do `u`, 27 de 27 com limite passaram e 5 de 5 sem limite saíram.
* Valem as regras da D-111 e o critério de motor morto da D-113.
* Só baterias completas entram. Se faltar tempo, o número de baterias é decidido pelo relógio, nunca pelo resultado.
**Velocidade real média entre 195 e 211 cm do encoder, no `u`:** local 0,75 = 115 cm/s (passou 4 de 4); sem limite = 124 cm/s (0 de 5). A fronteira
fica nessa faixa; é o `posicao` (D-112) que a explora, por isso o `u2` não ganha condição nova.
**Consequências:** `jetson/config/experimentos/u2.json` e um teste automático que compara com o `u`.

## D-115 — `u2`, baterias 1 a 6: nenhuma trava, mas o robô perdeu força durante a sessão

**Data:** 24/12/2026. **Contexto:** 48 largadas em 14 min (19:00–19:14), 12,30 → 11,94 V, sem ventilador. Nenhuma travou e nenhuma tem motor morto
pelo critério da D-113: a solda resolveu o mau contato. Vídeo externo só até a 34 (memória do celular cheia).
**Resultados:** com limite de velocidade, 42 de 42 passaram. Sem limite, 3 de 6 saíram da pista (2, 11 e 25). As 35 a 48 foram conferidas pela
câmera do robô: as 14 passaram. As 34 com vídeo batem com o log.
**Problema:** o robô foi ficando mais lento com os mesmos comandos.

| | `u` (22 e 23/12) | `u2`, 1º terço | `u2`, 3º terço |
|---|---|---|---|
| Velocidade na arrancada (25–80 cm), sem as globais | 90–94 cm/s, sem queda | 87 | 79 (cai com a ordem, p < 0,001) |
| Tempo 25–211 cm, local 0,45 | 1,78–1,95 s | 1,93–2,05 | 2,63–3,46 |
| Comando direito menos esquerdo na reta | −0,05 a −0,15 | −0,11 em média | até +0,28 (38 a 45) |

* **Não é a bateria:** com 11,98 a 12,15 V, em 23/12, a velocidade era a normal.
* **É mais do lado direito:** perto do fim ele precisa de mais comando que o esquerdo para andar reto, e o robô anda com a linha à esquerda.
* **Causa não provada.** A bateria caiu um pouco **mais** na arrancada do fim (36 → 41 mV, p = 0,04) com menos velocidade. Isso combina com atrito ou
  motor quente e não com mau contato, que gastaria menos. Foram 48 corridas seguidas; antes, o máximo tinha sido 15 com o motor direito rodando.
* **Apoio (relato da equipe):** o apoio passou a fazer barulho, como se enganchasse. É a suspeita principal: atrito ali freia o robô inteiro. Limpar antes da 49.
* **Cadeira na pista:** a partir da largada 27, uma cadeira ficou apoiada na chapa para tirar uma barriga. A velocidade não mudou nesse ponto (degrau de
  +2 % ± 7 %, já descontada a queda, que começou antes). Fica no mesmo lugar até o fim e é relatada.
* **Cabo USB na frente da câmera:** o cabo entre a Jetson e a ESP32 (identificado pela equipe) aparece no canto de baixo à esquerda da imagem desde a
  largada 1 e sobe durante a sessão. No `u` só aparecia uma ponta. Pode encobrir a base da linha; não se sabe se encosta no chão ou na roda.
**Decisão:**
* As 48 valem e nada é refeito por falta de vídeo. As 35 a 48 são as mais lentas: trocá-las seria escolher dado.
* A comparação entre condições é feita **dentro de cada bateria de 8**, com a velocidade real medida em cada corrida.
* Antes da 49: carregar, limpar o apoio, prender o cabo USB, girar as duas rodas com a mão e tirar o que estiver roçando. Voltam o ventilador e a pausa de 30 s (a D-113 os
  tinha tirado).
* Rodar só a bateria 7 (49 a 56) e comparar com o `u`. Voltou ao normal: seguir até a 96. Não voltou: o `u2` fecha com as baterias completas que
  tiver. O critério é a força do robô, não o resultado das corridas.
**Bateria 7 (25/12, largadas 49 a 56, 12,46 → 12,37 V):** apoio limpo e com lubrificante seco, sem barulho, sem as pausas de 30 s. Nenhuma travou e as 8
passaram (conferido nos 8 vídeos e na câmera do robô), inclusive a sem limite.
* **A força voltou:** tempos de 25 a 211 cm iguais ou um pouco menores que os do `u`: local 0,35 a 0,75 = 2,05 / 1,82 / 1,73 / 1,63 / 1,55 s; global
  0,45 / 0,55 = 2,68 / 2,06 s; sem limite 1,55 s. Os dois lados pedem de novo quase o mesmo comando na reta.
* O apoio é a explicação mais provável, mas os motores também descansaram uma noite: as duas coisas mudaram juntas.
* As cadeiras mudaram de lugar: antes uma, perto do U; agora duas, no meio da volta e no canto perto do U. Ficam assim até a 96.
* **Decisão:** seguir até a 96, com uma parada de 5 min e o apoio conferido na 72.
**Baterias 8 e 9 (25/12, largadas 57 a 72, 12,19 → 11,89 V):** nenhuma travou e não houve barulho. Com limite, 14 de 14 passaram; as 2 sem limite (63 e 68)
saíram da pista. Conferido nos 16 vídeos e na câmera do robô.
* **Sem queda de velocidade** da 49 à 72. Tempos de 25 a 211 cm nas 3 baterias: sem limite 1,41–1,55 s; local 0,75 / 0,65 / 0,55 / 0,45 / 0,35 = 1,48–1,55 /
  1,57–1,63 / 1,61–1,73 / 1,80–1,82 / 1,98–2,05; global 0,55 / 0,45 = 2,05–2,13 / 2,46–2,68.
* Entre a 58 e a 59 o fio do botão soltou e foi ressoldado (37 min de parada; tensão de 12,19 para 12,00 V). O cabo USB não aparece mais na imagem desde a 57.
**Baterias 10 a 12 (25/12, largadas 73 a 97, 12,53 → 12,33 V):** `u2` completo, 96 de 96. Nenhuma trava nem barulho; a 92 foi cancelada pelo botão e a
condição se repetiu na 93. Com limite 21 de 21 passaram; sem limite 0 de 3.
* **Voltou a perder um pouco de força** sem barulho: local 0,45 em 2,05–2,11 s (era 1,80–1,82 da 49 à 72). O apoio explica só parte da perda. As condições
  continuam comparáveis dentro de cada bateria. Não é a carga da bateria: a 73 (12,53 V) já largou mais lenta que a 72 (11,89 V).
* O botão de largada são dois jumpers encostados à mão: um toque pode valer por dois. Explica a 92 do `u2` e a 28 do `u`, canceladas em seguida à largada.
* Vídeos 92 a 96: o número está um atrás da largada (vídeo 92 = largada 93, …, 96 = 97). Conferido pelo tempo na reta.
**Consequências:** nada muda no código.

### D-116 — Resultado do `u2` e do `posicao`; as saídas da pista são a busca virando de lado; teste `busca`

**Contexto:** `u2` completo (96 corridas, 24 e 25/12) e `posicao` completo (40 corridas, 25/12, 18:10–18:20, 12,22 → 11,99 V), sem trava. Todas as saídas conferidas por
vídeo ou pela câmera do robô. Velocidade = média nos últimos 30 cm reais antes do U.
* **`u2`:** com limite passaram 84 de 84; sem limite 4 de 12. Na reta, o limite na pista toda é mais lento que o mesmo limite só perto do U nas 12 baterias: mediana
  +52 % com 0,45 (20 a 103 %) e +31 % com 0,55 (14 a 63 %).
* **`posicao`:** começando a frear 0, 30, 60 e 75 cm atrasado passaram 8 de 8; com 90 cm, 7 de 8. Velocidade mediana de chegada: 51, 60, 82, 103 e 110 cm/s.
* **Como ele sai (visto por quem operava):** ele passa do ponto, perde a linha, procura para o lado do U por 1,2 s
  (`busca_inverter_s`), vira a busca para o outro lado e só aí vai embora. Aconteceu nas 14 saídas (5 do `u`, 8 do `u2`, 1 do `posicao`), e nas 14 a linha já
  aparecia no canto da imagem no instante em que a busca virou. Só uma corrida virou a busca e ainda achou a linha (`posicao`, largada 7).
  Largadas: `u` 8, 17, 38, 40 e 65; `u2` 2, 11, 25, 63, 68, 75, 85 e 91; `posicao` 25. A 29 do `u` também perdeu a linha, mas com o motor morto (D-113): não conta.
* **Quanto mais rápido chega, mais tempo procura:** mediana de 0,17 s abaixo de 60 cm/s até 1,14 s entre 105 e 115 cm/s (correlação de postos 0,95 em 168 corridas).
  A saída mais lenta foi a 113 cm/s e a passagem mais rápida a 124 cm/s.
* **Em 7 das 14 uma roda também cai do MDF** (visto nos vídeos por quem operava): `u` 8, 17, 38, 40 e 65; `u2` 63 e 68. São as mais rápidas: 121 a 139 cm/s, mediana 128.
  Nas outras 7 (113 a 129 cm/s, mediana 114) ele fica em cima da placa até a busca virar. Na 63 e na 68 a roda já está na beira ou fora antes de a busca virar.
**O que isso muda:** a virada da busca está nas 14 saídas, mas nas mais rápidas o robô também passa da borda da placa. O limite medido depende do controle como está
(1,2 s de busca) e da folga entre a linha e a borda; não é uma medida de aderência. O 1,2 s veio da D-073, para outro problema (giro para a esquerda travado).
**Decisão:** teste `busca`, 20 corridas (10 baterias de 2), sempre sem limite: a busca vira em 1,2 s (como hoje) ou nunca vira. Número fixo, decidido antes da
primeira largada. Se quem não vira passar mais, a causa está mostrada; se sair do mesmo jeito, a explicação está errada. Só parâmetro, sem algoritmo novo.
Anotar as largadas em que uma roda cai do MDF: o resultado sai no total e separado por isso.
**Consequências:** `jetson/config/experimentos/busca.json` e 1 teste (300). O padrão de `busca_inverter_s` não muda.

### D-117 — Conferência de velocidade antes de um teste

**Contexto:** o robô perdeu força duas vezes no `u2` (D-115) e isso só apareceu depois, na análise. O lubrificante acabou; antes do `busca` é preciso saber se a limpeza a
seco bastou.
**Decisão:** teste `velocidade`: 3 largadas na condição local 0,45 do `u2` (a que mais muda quando falta força). `make teste-situacao TESTE=velocidade` mostra o tempo de
25 a 211 cm de cada largada e avalia o do meio das 3 últimas: boa até 1,95 s (o maior dos dias bons), um pouco lenta até 2,15 s (o pior das baterias 10 a 12), lenta acima.
Em 24/12 chegou a 3,46 s. Não entra nos resultados.
**Consequências:** `velocidade.json`; `situacao_teste.py` só mostra o tempo na reta em teste de uma condição (nos outros, revelaria a condição). 1 teste novo (301). Os
comandos dos motores não mudam.

### D-118 — Resultado do `busca` e o tempo do trecho com a curva

**Contexto:** `velocidade` e `busca` rodados em 26/12. `velocidade`: 1,84 / 1,85 / 1,87 s (boa), depois de limpar o apoio e pôr grafite de lápis. `busca`: 20 de 20 largadas,
12,31 → 12,17 V, sem trava. Quem operava não sabia a condição; as 20 saídas e chegadas anotadas por ele batem com os logs, os vídeos e a câmera do robô.
* **Virando a busca em 1,2 s, 1 de 10 completou; sem virar, 10 de 10** (p = 0,0001, Fisher). Chegaram ao U na mesma velocidade (medianas 121 e 117 cm/s).
* Sem virar, ele achou a linha com 1,17 a 1,28 s de busca: faltavam menos de 0,1 s para o limite de 1,2 s. A explicação da D-116 está certa.
* Em nenhuma ele caiu da placa antes de a busca virar. Folgas medidas: 25 cm da linha de volta até a borda ao lado (37 cm
  a partir do meio do U) e 46 cm do fundo do U até a borda da frente; MDF de 6 mm. (Corrigido em 26/12: os 37 cm tinham entrado como folga da frente.)
**Tempo do trecho com a curva:** medido nos vídeos com o celular parado (`u2` 49 a 97, `posicao`, `busca`), entre dois pontos fixos da fita, um na ida e outro na volta. Os
vídeos foram alinhados pelo contorno da fita (erro típico menor que 1 ponto da imagem). Medianas:
* `u2` (6 baterias): local 0,75 / 0,65 / 0,55 / 0,45 / 0,35 = 3,85 / 3,84 / 3,81 / 3,82 / 3,92 s; global 0,55 / 0,45 = 4,10 / 4,60 s. O global é mais lento que o local de
  mesmo valor nas 6 baterias: +0,31 s (0,55) e +0,90 s (0,45) em média.
* `posicao`: atraso 0 / 30 / 60 / 75 / 90 cm = 4,19 / 3,75 / 3,81 / 3,84 / 3,94 s.
* `busca` sem virar: 4,02 s. **Chegar sem limite não ganha tempo:** o que ele ganha na reta, gasta procurando a linha. A comparação com o `u2` é entre dias diferentes.
**Consequências:** nada muda no código. `busca_inverter_s` continua 1,2 por padrão; com limite antes do U a busca não chega a virar.
