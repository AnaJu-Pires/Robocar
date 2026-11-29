# 10 — Requisitos da placa única (para quem vai desenhar)

**Objetivo:** juntar numa **placa de cobre só** o que hoje está em duas: a placa da ESP32 (v0.8,
[hardware/placa_esp32/](../hardware/placa_esp32/)) e a placa do fusível (improvisada; o desenho corroído dela é a
[placa de distribuição, D-036](decisoes.md)). A Jetson e a ESP32 **continuam separadas**: a ESP32 recebe comandos pelo
USB, como hoje. Decisão: [D-040](decisoes.md).

Este documento diz **o que** a placa precisa ter. **Como** desenhar (tamanho, posição das peças, roteamento) é de quem
desenha, respeitando o chassi.

## 1. O que entra e o que não entra

| Entra | Não entra (e por quê) |
|---|---|
| Energia: XT60 da bateria → **fusível 7 A** → chave (fora da placa, por 2 fios) → saídas para os 2 XL4016 (em estrela), VBAT, LED "chave ligada", diodo de proteção (bloco B1) | **Fita de LED:** vai no **USB da Jetson** (5 V regulado, acende com a Jetson). Só um lugar reservado, não montado (bloco B7) |
| ESP32 DevKit V1 de 30 pinos **em barra fêmea** (B3) | **Botão no J41 da Jetson** (opção a, D-028): a equipe escolheu desligar pelo botão de largada (D-039) |
| 2 módulos DRV8833 em barra fêmea, 470 µF cada, pull-down do nSLEEP (B2) | **Alimentar a Jetson pelos pinos 5 V do J41:** testado em 21/11, a Jetson desligava no boot. A Jetson continua no plugue P4, vindo do XL4016 #1 |
| Divisor da bateria 220 k / 47 k (B1 → B3) | **Os XL4016:** são módulos prontos, ficam fora da placa, ligados por fios |
| Encoders (J12, J13) a 3,3 V (B4) | |
| **Botão de largada/desligar** (táctil, na própria placa, com acesso por cima) e **LED de estado grande** no GPIO2 (B5, B6) | |

## 2. Pinagem da ESP32 (não mudar)

Igual ao [config.h](../firmware/robocar_esp32/config.h) e ao [03_hardware.md](03_hardware.md#6-pinagem-da-esp32). Se a
placa usar estes pinos, **o firmware não muda** e a placa v0.8 continua servindo de reserva.

| Função | GPIO | Pino da DevKit | Observação |
|---|---|---|---|
| Motor esquerdo IN1 / IN2 | 33 / 25 | 7 / 8 | IN1 → IN2+IN4 do módulo; IN2 → IN1+IN3 (ponte espelhada, D-013) |
| nSLEEP driver esquerdo | 32 | 6 | 10 kΩ para o GND |
| Encoder esquerdo A / B | 26 / 27 | 9 / 10 | |
| Motor direito IN1 / IN2 | 19 / 21 | 21 / 20 | idem |
| nSLEEP driver direito | 18 | 22 | 10 kΩ para o GND |
| Encoder direito A / B | 17 / 16 | 24 / 25 | |
| Bateria (ADC) | 36 | 2 | divisor 220 k (de VBAT) / 47 k (para o GND): 12,6 V → 2,22 V |
| Largada / desligar | 4 | 26 | botão para o GND (pull-up interno). Apertar e soltar = largada; segurar 3 s parado = desligar |
| LED de estado | 2 | 27 | LED da DevKit + LED externo (B6) |
| + dos encoders | 3V3 | 30 | |

**Pinos livres** (se precisarem de mais alguma coisa; avisem antes, porque o firmware muda):

| GPIO | Pino | Serve para | Cuidado |
|---|---|---|---|
| 13 | 13 | saída ou entrada | nenhum: é o melhor livre (reservado para o B7) |
| 22, 23 | 17, 16 | saída ou entrada | nenhum |
| 34, 35, 39 | 4, 5, 3 | **só entrada**, sem pull-up interno | precisam de resistor de pull-up externo |
| 14 | 11 | entrada | solta PWM no boot: não usar para nada que liga |
| 5, 15 | 23, 28 | — | pinos de boot: evitar |
| 12 | 12 | **não usar** | se estiver em nível alto no boot, a ESP32 não liga |
| 0, 1, 3 | — | **não usar** | boot e a serial do USB (o link com a Jetson) |

## 3. Blocos

### B1 — Energia (o circuito da placa de distribuição, D-036)

```
XT60 ─ BAT+ ─[F1 7 A, 5×20]─ FUS+ ─ fio ─► chave KCD1 (no chassi) ─ fio ─► SW+
SW+ ─► par de fios para o XL4016 #1 (Jetson)        ┐ em estrela: cada um com o seu par,
    ─► par de fios para o XL4016 #2 (motores)       ┘ sem passar um pelo borne do outro
    ─► VBAT (trilha até o divisor do B3)
    ─► R 4,7 kΩ ─► LED verde ─► GND                  aceso = chave ligada (~2 mA)
    ─┤◄─ D1 1N5408 ─ GND                             só proteção contra inversão: queima o fusível
GND (BAT−) ─► XL4016 #1 −, XL4016 #2 −
```

* **Nunca** usar 1N4728 no D1 (é zener de 3,3 V: vira curto). Sem 1N5408/1N400x, D1 fica vazio.
* O fusível fica **logo depois da bateria**: protege todo fio que sai dela, inclusive os da chave.
* Peças já compradas: fusível e clipes 5 × 20 (itens 14 e 15), chave KCD1 (16), cabinho 0,75 mm² (19 e 20), XT60.

### B2 — Motores

* 2 módulos DRV8833 (um por motor), **em barra fêmea**, com os 2 canais em paralelo (IN1+IN3, IN2+IN4, OUT1+OUT3,
  OUT2+OUT4), como na v0.8.
* VM = **7,2 V** do XL4016 #2, que **volta** para a placa por um par de fios (VM+, VM−) e se divide nela para os 2
  drivers. Um **470 µF / 16 V** junto do VCC/GND de cada driver.
* **GND dos drivers por trilha até o fio do XL4016 #2**, sem passar por baixo da ESP32 (D-025): a corrente do motor não
  deve passar pelo terra da ESP32.
* nSLEEP de cada driver no seu GPIO, com **10 kΩ para o GND**: o driver dorme no boot e com a ESP32 desligada (é o que
  garante que o robô não anda quando a Jetson desliga).
* Saída de cada motor: 2 pontos (M+, M−) para o cabo do motor.

### B3 — ESP32

* DevKit V1 30 pinos em **2 barras fêmea 1×15**, fileiras a **25,4 mm** (medir a peça).
* Alimentação **só pelo USB** (vem da Jetson, como hoje). **Não** ligar o VIN/5V da DevKit a outra fonte junto com o USB.
* **Área sem cobre embaixo da antena** (a ponta oposta ao USB).
* **USB acessível** com a placa montada (para gravar o firmware sem desmontar).
* Divisor 220 k / 47 k do VBAT (B1) para o GPIO36.

> **Atenção (29/11/2026, D-045):** na placa v0.8 os motores (e seus encoders) ficaram nos conectores **trocados**: o
> conector do motor "esquerdo" vai na roda direita. O software compensa com `esp32.trocar_motores` = true. Na placa
> nova, ligue o motor da roda **esquerda** (olhando o robô por trás) nos pinos do motor esquerdo da tabela, volte
> `trocar_motores` para **false** e confira com `make movimento OPCOES="--lados"` (rodas no ar).

### B4 — Encoders

* J12 (esquerdo) e J13 (direito): **A, B, −, +**, com o **+ no 3V3 da DevKit**. **Nunca** 5 V ou VM no + do encoder
  (a ESP32 não aceita mais de 3,3 V).
* Ligação direta nos GPIOs (pull-up interno). **O encoder esquerdo deu 0 em todas as corridas de 22/11**: conferir esse
  caminho (ilhas, soldas, cabo) com cuidado na placa nova.

### B5 — Botão de largada / desligar

* Chave táctil de **pulso** 6 × 6 mm, haste alta (≥ 9 mm), **por cima**, num lugar que dê para apertar com o robô
  montado e sem encostar na Jetson.
* Entre o GPIO4 e o GND. **Nada de jumper fixo nem botão com trava**: preso apertado, ele pede para desligar a Jetson.
* Opcional: 2 pinos em paralelo com o botão, para um botão remoto.

### B6 — LED de estado

* **LED de 3 ou 5 mm de alto brilho** (vermelho ou verde), do **GPIO2** para o GND por **1 kΩ**, **visível de cima**. O LED
  da DevKit é pequeno e fica escondido. Mesmo pino, então o firmware não muda.
* Significados (D-039): aceso = andando/armado; pisca devagar = pronto; pisca rápido = falha de bateria; **pisca muito
  rápido = desligando a Jetson (NÃO cortar a chave)**; **2 piscadas por segundo = pode cortar a chave**.

### B7 — Fita de LED (reservado, **não montar**)

A fita vai no USB da Jetson. Só se o teste mostrar que precisa ligar/desligar pela ESP32: lugar para um MOSFET de
nível lógico (AO3400 ou IRLZ44N) no lado do GND da fita, porta no **GPIO13** por 100 Ω com 100 kΩ para o GND, e um
conector de 2 pinos (+5 V, − da fita). O +5 V teria de vir do XL4016 #1 por um fio próprio: a placa não tem 5 V.

## 4. Conectores e fios

| Ponto | Fio | Corrente |
|---|---|---|
| BAT+ / BAT− | pigtail do XT60, 0,75 mm² | até ~5,3 A de pico |
| CHAVE 1 / CHAVE 2 | 2 fios 0,75 mm² até a KCD1 | idem |
| XL1+ / XL1− (para o XL4016 #1) | par 0,75 mm² | ~1,2 A (Jetson em 5 W; até ~2 A) |
| XL2+ / XL2− (para o XL4016 #2) | par 0,75 mm² | até ~4,3 A no pico (motores travados) |
| VM+ / VM− (volta do XL4016 #2) | par 0,75 mm² | idem, em 7,2 V |
| M+ / M− esquerdo e direito | cabo do motor | 1,9 A cada no pico |
| J12, J13 (encoders) | cabo do motor (4 vias) | mA |
| USB da ESP32 | cabo até a Jetson | — |

Fios soldados direto nas ilhas, com **alívio de tração** (abraçadeira no chassi a 2–3 cm da placa; a solda não segura
puxão). Nada de protoboard nem Dupont na potência.

## 5. Correntes, fusível e largura de trilha

| Grandeza | Valor | Origem |
|---|---|---|
| Motor travado em 7,2 V | ≈ 1,9 A cada | 1,6 A em 6 V (RoboCore) × 7,2/6 [E] |
| DRV8833 com canais em paralelo | 2,4 A | TI [V] |
| Jetson em 5 W | ≈ 1,2 A na bateria (modo usado; medido 3,7 ms/quadro, 60 fps) | [E] |
| Pico total | ≈ 5,3 A na bateria | 2 motores travados + Jetson, bateria em 10 V [E] |
| **Fusível** | **7 A**, 5 × 20, logo depois da bateria | entre o pico e o limite do fio |
| Fio | 0,75 mm² (~18 AWG) | aguenta mais que 7 A |

Largura de trilha (IPC-2221, cobre de 35 µm, face externa):

| Caminho | Corrente de projeto | Mínimo | Recomendado |
|---|---|---|---|
| BAT+ → fusível → chave → SW+ → saídas dos XL4016, e o GND da bateria | 7 A (o fusível) | 3 mm (≈ 7 A com +20 °C) | **4 mm** ou ilha larga, e **estanhar** |
| VM e GND dos drivers, saídas dos motores | 1,9 A por motor | 1,5 mm (≈ 3,2 A com +10 °C, como a v0.8) | 1,5–2 mm |
| Sinais, 3V3, encoders, VBAT | mA | 1,0 mm (corrosão manual) | 1,0 mm |

* Os 12,6 V da bateria **longe** dos 3,3 V da ESP32: nenhuma trilha de bateria passando entre pinos da ESP32.
* Se for **corrosão caseira** (como as outras): face simples, trilha ≥ 1 mm, folga ≥ 0,5 mm, ilhas grandes, jumpers de
  fio quando não couber (regras da [D-015](decisoes.md)).

## 6. Conferir antes de ligar (para a placa nova)

1. Sem ESP32 nem módulos, multímetro em continuidade: **sem curto** entre BAT+, SW+, VM, 3V3 e GND; fusível
   BAT+ ↔ FUS+; chave FUS+ ↔ SW+.
2. Bateria, chave ligada, sem os XL4016: LED verde aceso, tensão da bateria nas saídas XL1 e XL2.
3. XL4016 #2 ligado, **sem os módulos**: 7,2 V entre VCC e GND de cada soquete de DRV8833.
4. Divisor: com a bateria cheia, ~2,2 V no pino do GPIO36 (soquete da ESP32).
5. Depois encaixar tudo e seguir as etapas 4 e 5 do [roteiro de testes](09_roteiro_testes.md) (serial, watchdog,
   motores e **os dois encoders**).

## 7. Prazo e reserva

* A placa precisa estar **montada e testada até 02/12**: na inspeção de 04/12 o robô tem de estar como vai correr (§4.9
  do regulamento veta troca substancial de componentes durante o torneio).
* Se não ficar pronta a tempo, corremos com a **v0.8 + placa de fusível** atuais. Por isso a pinagem não muda.
