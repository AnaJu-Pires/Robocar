# Chassi v4 — tutorial de montagem

**Manual com imagens, passo a passo:** [manual/manual_montagem.pdf](manual/manual_montagem.pdf) (gerado do modelo 3D por `fonte/manual.py`).

Ordem pensada para nada ficar inacessível: tudo o que se solda ou aperta **embaixo** do andar 2 é feito antes de ele
fechar. Os andares 2 e 3 são montados fora do carro e ligados no andar 1 por baixo antes de baixar (passo 5).
Comprimentos dos fios: [verificacao.md](verificacao.md) (corte = rota × 1,10 + 20 mm). Decisões: D-036 a D-042 em
[docs/decisoes.md](../../docs/decisoes.md).

![Montado](imagens/vista_3d.png)

```
 z (mm)
 99-102   ANDAR 3  placa da ESP32 + botão de desligar + mastro da câmera (câmera e luz no topo)
 50-53    ANDAR 2  Jetson (portas para trás) + placa de distribuição atrás dela
 12-18    ANDAR 1  motores + rodas no eixo, 2 XL4016 na frente, bateria atravessada atrás, chave na parede de trás
          trás ◄──────────────────────── eixo ─────────────────────────► frente (esfera)
```

---

## 0. Antes de começar

**Ferramentas:** ferro de solda de 40 W ou mais, estanho, multímetro, chave Philips pequena e chave de fenda curta
(≤ 40 mm, para os trimpots), alicate de corte, estilete, serrinha, parafusadeira, brocas 2,5 / 3,0 / 3,5 / 5 / 7 mm,
cola branca (PVA), super cola ou epóxi, termorretrátil + isqueiro ou soprador, fita isolante, ~20 abraçadeiras finas
(2,5 mm), lixa.

**Conferir as peças de MDF: 20** (chapa 1: 14; chapa 2: 6). Em dobro: parede_frente, pilar_tras, pilar_frente,
poste_mastro, orelha_camera. Montar **tudo a seco** primeiro; colar só depois que encaixou.

**Parafusos** (o que cada um prende está em cada passo):

| Peça | Qtd |
|---|---|
| Kit espaçador M2,5 nylon 12 mm (com porca e parafuso M2,5 × 6) | 4 usados (Jetson) |
| Kit espaçador M3 nylon 10 mm (com porca e parafuso M3 × 6) | 2 usados (placa de distribuição) |
| M2 × 16 + porca M2 | 4 + 16 (câmera) e os dos suportes dos motores |
| M2,5 × 10 + porca | 2 (esfera) |
| M3 × 10 | 4 (2 pisos + 2 pivô da câmera) |
| M3 × 12 | 18 (8 XL4016 + 4 andar 2 + 4 andar 3 + 2 trava da câmera) |
| M3 × 16 | 4 (placa da ESP32) |
| Porca M3 | ~50 |

---

## 1. Preparar as peças (bancada)

**1.1 Furar à mão.** Os furos das peças compradas vêm **gravados** (círculo do tamanho do furo + cruz no centro).
Ponha a peça em cima e confira que os furos dela caem nos círculos; fure na cruz, parafusadeira devagar, madeira por
baixo para não lascar. Se não cair, marque pelo furo da peça.

| Marca gravada | Onde | Broca |
|---|---|---|
| Jetson (4) | andar 2 | 3,0 mm (pino M2,5 do espaçador) |
| placa de distribuição (2) | andar 2 | 3,5 mm |
| trimpots dos XL4016 (4) | andar 2, na frente | 7 mm. Antes, meça no seu XL4016 onde ficam os parafusinhos dos trimpots e confira com a marca |
| XL4016 (8) | piso dianteiro | 3,5 mm |
| esfera (2) | piso dianteiro | 3,0 mm |
| suportes dos motores (4) | piso traseiro | 2,5 mm |
| placa da ESP32 (4) | andar 3 | 3,5 mm |
| botão de desligar | andar 3, lado direito | **5 mm** (botão comum colado por cima: só passam os fios) ou 12 mm (botão de painel) |
| câmera (4) | placa da câmera | 2,5 mm |

**1.2 Espaçadores da Jetson:** corte 4 espaçadores M2,5 de 12 mm para **6 mm** com a serrinha, pelo lado da rosca
fêmea (o pino de rosca fica inteiro). Lixe o corte reto.

**1.3 Porcas presas:** ponha uma porca M3 em cada bolso das paredes da frente (andar 2) e de cada pilar (andar 3).
Um pingo de super cola na borda segura a porca no lugar (sem cola na rosca).

**1.4 XL4016 na bancada (T03):** alimente cada um pela fonte de bancada (12 V), **sem nada na saída**, e regule:
**#1 = 5,2 V** (Jetson), **#2 = 7,2 V** (motores). Marque #1 e #2 na placa.

**1.5 Placa de distribuição:** corroída e soldada pela [folha de montagem](../../hardware/placa_distribuicao/fabricacao/2_montagem.pdf):
clipes do fusível, R1, LED verde (perna longa para cima), D1 1N5408 com a faixa no lado do SW+ (ou vazio).
**Ainda sem fios.** Multímetro: BAT+, FUS+, SW+ e GND sem continuidade entre si.

**1.6 Luz da câmera:** corte 2 pedaços de fita COB de 25 mm (nas marcas de corte); corte fora o controle de toque e
emende os 2 pedaços **em paralelo** direto no cabo USB (vermelho no +, preto no −; confira com o multímetro numa porta
USB: 5 V). Cole os 2 pedaços um em cima do outro na frente da placa da luz; os fios passam pelo furo de 3 mm.

**1.7 Botão de desligar:** solde 3 jumpers Dupont fêmea de 15 cm. Pino 17 (3V3) → **10 kΩ** → terminal A; pino 18 →
**1 kΩ** em série → terminal A; pino 20 (GND) → terminal B. Termorretrátil em tudo. (Ligação completa:
[hardware/placa_desligar](../../hardware/placa_desligar/README.md).)

---

## 2. Andar 1: base

![Andar 1](imagens/vista_andar1.png)

1. **Pisos:** encaixe o piso dianteiro sobre o traseiro e una com **2 M3 × 10 + porca**.
2. **Paredes:** berço de trás, berço da frente, berço esquerdo e as 2 paredes da frente nos rasgos dos pisos. Conferiu
   a seco → cola branca nos encaixes. **Não** cole nada no andar 2.
3. **Chave geral:** encaixe a KCD1 no recorte da parede de trás do berço, por fora, até travar. **ON para cima.**
4. **Motores:** motor no suporte, suporte no piso traseiro com **M2 × 16 + porca**. Rodas no eixo.
5. **Esfera:** no piso dianteiro, **M2,5 × 10** por baixo, porca em cima. Ponha o carro na mesa: as 2 rodas e a esfera
   têm de tocar juntas.
6. **XL4016:** no piso dianteiro, **bornes virados para o eixo** (para trás), **#1 à esquerda, #2 à direita**. Cada
   furo: **M3 × 12** por cima, **2 porcas M3 empilhadas** entre o XL4016 e o MDF (espaçador), porca por baixo.
7. **Fita isolante** em cima dos dissipadores dos 2 XL4016 (as porcas da Jetson ficam 4 mm acima deles).
8. **Pino de trava:** prego ou arame de 3 mm, 35 mm, dobrado em L.

---

## 3. Andar 2, fora do carro

![Andar 2](imagens/vista_andar2.png)

1. **Pilares:** cole os 4 pilares no andar 2 (abas nos rasgos; porcas presas em cima).
2. **Jetson:** pino dos 4 espaçadores cortados (6 mm) pelos furos, **porca M2,5 por baixo**. Jetson por cima,
   **portas para trás**, com os **parafusos M2,5 × 6** do kit. Ela tem de entrar agora: com o andar 3 fechado não dá
   mais para colocá-la (a placa de distribuição bloqueia por trás).
3. **Placa de distribuição:** espaçadores M3 de 10 mm nos 2 furos.
   * O **da frente**: pino pelo furo + porca M3 por baixo.
   * O **de trás** (fica 2,8 mm acima da chave geral): **corte o pino rente ao MDF e cole** o espaçador (epóxi ou
     super cola). **Sem porca embaixo.**
   * A placa vai por cima com os **parafusos M3 × 6** do kit. Fusível ainda **fora**.
4. **Soldar os fios na placa de distribuição** (por baixo dela; bitola 0,75 mm²; cortes do modelo):

| Fio | Pad da placa | Corte | Sai por |
|---|---|---|---|
| pigtail vermelho + preto | BAT+ / BAT− | 132 mm | passa-fio de trás à direita (XT60) |
| vermelho | CHAVE 1 | 91 mm | passa-fio da chave |
| vermelho | CHAVE 2 | 91 mm | passa-fio da chave |
| par vermelho + preto | XL1 + / XL1 − | 151 mm | passa-fio na frente da placa |
| par vermelho + preto | XL2 + / XL2 − | 145 mm | o mesmo passa-fio |
| fino (0,2 mm²) | VBAT | 177 mm | sobe depois para a ESP32; Dupont de 1 via no meio |

   Passe as pontas soltas pelos passa-fios para baixo. Ainda **não** solde o XT60.
5. **Fio da Jetson (P4):** par vermelho + preto de **118 mm**. Passe a ponta **de cima para baixo** pelo passa-fio
   esquerdo (o de 10 mm) e **só depois** solde o plugue P4 em cima (centro = +).

---

## 4. Andar 3, fora do carro

1. **Placa da ESP32:** cada furo com **M3 × 16** por cima, **2 porcas M3 empilhadas** entre a placa e o MDF, porca
   por baixo. **USB-C para trás, borda dos motores para a frente.**
2. **Botão de desligar:** **cole o botão por cima** do andar 3 (base no MDF; super cola ou epóxi) e passe os fios
   pelo furo de 5 mm. (Botão de painel: entra pelo furo de 12 mm, porca por baixo.)
3. **Mastro:** cole os 2 postes no andar 3 e a travessa entre eles (abas nos rasgos).
4. **Fios do VM** (já soldados em J2/J3 da placa, ≥ 216 mm o esquerdo e ≥ 156 mm o direito; se curtos, emende longe
   da placa): passe as pontas soltas **de cima para baixo** pelos passa-fios do VM do andar 3.
5. **Cabos dos motores:** a ponta da placa passa **de baixo para cima** pelos passa-fios na frente da placa (andar 3).
   Se o conector não passar, passe os fios um a um e encaixe depois.

---

## 5. O "sanduíche": ligar tudo embaixo e baixar o andar 2

Com o andar 2 seguro **em pé atrás do carro** (ou por outra pessoa) e o andar 3 **solto** em cima dele:

1. **VM:** passe as pontas do VM (vindas do andar 3) pelos passa-fios do andar 2 (esquerdo: o de 10 mm; direito: o de
   8 mm) e aperte no **OUT do XL4016 #2**: os 2 vermelhos juntos no OUT+, os 2 pretos juntos no OUT−. **No mesmo
   aperto, o zener 1N5346B:** perna da faixa torcida com os vermelhos, a outra com os pretos; o corpo deitado no
   piso, na frente dos bornes.
2. **XL4016 #1:** par XL1 no **IN** (vermelho no +); fio do P4 no **OUT** (vermelho no +).
3. **XL4016 #2:** par XL2 no **IN**.
4. **Chave:** fio CHAVE 1 num terminal da chave, CHAVE 2 no outro (solde; termorretrátil).
5. **XT60:** solde o XT60 do chassi no pigtail (vermelho no + do conector; **confira com o XT60 da bateria antes**).
6. **Cabos dos motores:** passe pelos passa-fios atrás da Jetson (andar 2) e ligue nos conectores dos encoders.
7. Puxe de leve cada fio por cima para tirar a folga. **Baixe o andar 2** nas abas das paredes e aperte os
   **4 M3 × 12** nas porcas presas.
8. **Com o andar 3 ainda levantado** (tudo desligado): P4 no J25 da Jetson (jumper J48 colocado); flat da câmera no CSI
   da Jetson; fios do botão no J41 (**pinos 17, 18 e 20**).
9. **Andar 3:** encaixe nos pilares e aperte os **4 M3 × 12** nas porcas presas. Encaixe os cabos dos motores em
   J10/J12 (esquerdo) e J11/J13 (direito); o VBAT (Dupont) em J1.

---

## 6. Câmera e cabos de cima

1. **Câmera:** encaixe o flat na câmera (contatos para o lado certo, trava fechada). Câmera **na frente** da placa
   da câmera, lente para fora: **M2 × 16** pela frente, **3 porcas M2** atrás da placa da câmera (espaçador), MDF, porca
   de trava. O flat sai por baixo, entre a câmera e o MDF.
2. **Giro da câmera:** placa da câmera e placa da luz entre as 2 orelhas; orelhas nos postes com o **pivô (M3 × 10 +
   porca)** e a **trava (M3 × 12 + porca)** de cada lado. Gire até **45°** (número gravado) e aperte.
3. **Flat na câmera** (a outra ponta já está no CSI, passo 5.8), contornando a frente do andar 3. Gire a câmera de
   25° a 65°: o flat não pode esticar.
4. **USB:** Jetson → ESP32 (cabo curto); Jetson → luz. O cabo da luz sobe por trás da câmera: abraçadeiras nos
   passa-fios do VM e do motor esquerdos e na travessa do mastro.
5. Abraçadeiras nos outros fios; nenhum encostando na roda.

---

## 7. Primeira vez ligado (nesta ordem)

1. **Sem bateria:** multímetro em continuidade: BAT+ ↔ GND, SW+ ↔ GND e OUT dos XL4016 **sem curto**.
2. **Fusível** no clipe. **Tirem o P4 da Jetson e o USB da ESP32** (só para este primeiro teste).
3. **Bateria** no berço (desliza pela direita), pino de trava, XT60. **Chave ON:** LED verde acende.
4. Medir: **5,2 V no P4** (centro +) e **7,2 V em J2/J3**. O zener tem de ficar **frio**. Se algo estiver errado:
   chave OFF.
5. Chave OFF → P4 na Jetson → chave ON: a Jetson liga e a luz da câmera acende. Depois, USB da ESP32.
6. **Botão de desligar** (T15): segurar 2 s; anotar se a luz e o LED de energia da ESP32 apagam no fim.
7. Motores com as **rodas no ar** primeiro.

## 8. Conferência final

* Régua: **≤ 250 × 150 mm** em planta (dá ~176 × 143).
* Girar a câmera de 25° a 65° à mão: nada bate, o flat acompanha.
* Trocar a bateria cronometrando.
* **Tombamento (T21):** carro completo numa tábua, inclinar de lado devagar: uma roda só pode levantar acima de
  **37°**.
* **VM na frenagem (T22):** multímetro em MIN/MAX no OUT do XL4016 #2, 10 frenagens fortes: **≤ 10,5 V**.
* Pesar o carro e mandar o peso (o modelo calcula 671 g).

## Cabos (referência)

| Cabo | Bitola / tipo | De → para | Corte | Passa por |
|---|---|---|---|---|
| pigtail_xt60_fusivel | 0,75 mm² vermelho + preto | XT60 do chassi → BAT+ / BAT− | **132 mm** | passa-fio de trás (direita) do andar 2 |
| fusivel_chave | 0,75 mm² vermelho | CHAVE 1 → terminal da chave | **91 mm** | passa-fio da chave |
| chave_placa | 0,75 mm² vermelho | terminal da chave → CHAVE 2 | **91 mm** | passa-fio da chave |
| alim_xl1 | 0,75 mm² vermelho + preto | XL1 ± → IN do XL4016 #1 | **151 mm** | passa-fio na frente da placa de distribuição |
| alim_xl2 | 0,75 mm² vermelho + preto | XL2 ± → IN do XL4016 #2 | **145 mm** | idem |
| xl1_p4_jetson | 0,75 mm² vermelho + preto | OUT do #1 → P4 | **118 mm** | passa-fio esquerdo (10 mm) do andar 2 |
| vm_e | 0,75 mm² vermelho + preto | OUT do #2 → J2 | precisa ≥ **216 mm** | esquerdo do andar 2 → esquerdo do andar 3 |
| vm_d | 0,75 mm² vermelho + preto | OUT do #2 → J3 | precisa ≥ **156 mm** | direito do andar 2 → direito do andar 3 |
| vbat | 0,2 mm² | VBAT da placa de distribuição → J1 | **177 mm** | passa-fio do VM esquerdo do andar 3; Dupont de 1 via no meio |
| motor_esq / _dir | cabo de 6 vias original | encoder → J12 + J10 / J13 + J11 | precisa ≥ 141 mm | atrás da Jetson (andar 2) → na frente da placa (andar 3) |
| usb_jetson_esp32 | USB-A ↔ USB-C | Jetson → ESP32 | ≥ 70 mm | cabo de 15–20 cm |
| j41_desligar | 3 Dupont fêmea | J41 17, 18, 20 → botão | ≥ 68 mm | direto, embaixo do andar 3 |
| luz | cabo USB da fita | USB da Jetson → placa da luz | ~40 cm | por trás da câmera, 3 abraçadeiras |
| ffc_camera | flat 15 vias | CSI → câmera | ≥ 127 mm (tem 150) | frente do andar 3, folga para girar |
