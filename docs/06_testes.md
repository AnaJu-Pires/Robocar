# 06 — Testes

Três níveis, do mais barato ao mais caro. **Não avance de nível com falha no anterior.**

## Nível 1 — Automático (PC ou Jetson, sem hardware)

```bash
make testes       # unittest: visão, controle, protocolo, link serial (porta falsa), configuração
make benchmark    # tempo por quadro: algoritmo atual x original, nesta máquina
```

Rode **antes de levar qualquer mudança ao carro**. As imagens sintéticas pegam erros de lógica, mas não substituem a câmera real.

Situação em 09/11/2026 [V]:
* 35 testes passando no PC (Python 3.11, OpenCV 5);
* compatibilidade com Python 3.6 conferida com `vermin`;
* integração Jetson ↔ "ESP32 simulada" por pseudo-terminal: pedido de versão, armar em PRONTO, 145 comandos recebidos armado e desarme ao sair;
* firmware: só checagem de sintaxe (cabeçalhos simulados dos cores 2.x e 3.x). **Falta compilar na Arduino IDE.**

## Nível 2 — Bancada e nível 3 — Pista

Baseado na aba PLANO TESTES da planilha da equipe, atualizado para a lista de componentes atual.
Em cada ensaio, medir tensão, corrente e temperatura. Não ligar o robô completo no primeiro dia.

| ID | Fase | Procedimento | Critério de aprovação | Segurança |
|---|---|---|---|---|
| T00 | Compra | Conferir estoque dos itens 01–20 e o frete no carrinho | Pedidos feitos; prazos anotados em `compras/README.md` | Não trocar modelo sem atualizar a planilha |
| T01 | Jetson | Fonte de bancada 5,1–5,2 V (≥ 4 A) → P4 → J25 com J48 fechado; `make testes` e `make visao` | Boot sem reinícios; câmera abre; anotar fps e tempo de processamento | Conferir a polaridade do P4 (centro +) |
| T02 | Bateria | Carga no B3 pelo conector de balanceamento | 12,3–12,6 V e células equilibradas | Fora do robô, no Lipo Sack, supervisionada |
| T03 | Conversores | Ajustar os XL4016 (5,2 V e 7,2 V) com carga resistiva | Tensões estáveis sob carga | **Sem** Jetson e sem motores ligados |
| T04 | Alimentação | Jetson pelo XL4016 #1 com visão rodando | ≥ 4,75 V no jack; plug P4 sem aquecer | Senão: pinos 5 V do J41 ([03](03_hardware.md)) |
| T05 | Motores | `make bancada`, PWM baixo, uma placa DRV8833 em paralelo por motor | Rodas giram no sentido certo (`INVERTER_*`); driver sem aquecer | **Rodas suspensas** |
| T06 | Encoders | **Assim que os motores chegarem, antes de corroer a placa:** ligar o + e o − do encoder (preto e azul) em 3,3 V da fonte de bancada (ou do pino 3V3 da DevKit) e medir A e B (amarelo e verde) girando a roda à mão; depois, na placa montada, medir os furos dos GPIO 32/33/25/26 no soquete | A e B alternam entre ~0 e ~3,3 V | Nada acima de 3,3 V em GPIO; se não funcionar em 3,3 V, ver o plano B da D-018 |
| T07 | Encoders | Girar a roda 10 voltas e ler `enc_e`/`enc_d` no log | Pulsos/volta medidos e sinal coerente com o sentido | — |
| T08 | Segurança | Matar o programa da Jetson com o robô armado (rodas suspensas) | Freia em < 250 ms; desarma em 1 s; LED apagado | — |
| T09 | Carga | 50 acelerações e frenagens com a visão rodando | Jetson sem reinício; 7,2 V estáveis; DRV8833 e motores sem esquentar demais | Medir consumo |
| T10 | Mecânica | Chassi montado | Dentro de 250 × 150 mm; nada raspa; centro de massa entre as rodas | — |
| T11 | Visão | Calibrar na pista de teste; variar a iluminação; comparar modos da câmera | ≥ 30 fps reais; linha estável; anotar a **latência medida** | — |
| T12 | Controle | Pista com R100, cruzamento de 90°, X e bifurcação, em velocidade crescente | Não perde a linha; anotar velocidade máxima e μ estimado | — |
| T13 | Box | Marca de box de teste e linha terminando no box | Para dentro do box em **100 %** das tentativas | — |
| T14 | Competição | 20 voltas seguidas sem intervenção | Zero reinícios e zero erros em cruzamento; anotar tempo médio e melhor volta | — |
| T15 | Desligar | Com o `robocar.service` rodando (ou `make carro`) e o robô parado, **segurar a largada 3 s** ([D-039](decisoes.md)). Cronometrar do LED começar a piscar muito rápido até a Jetson parar de responder a `ping blitz-desktop.local` no PC; ligar de novo e ver `journalctl -b -1 -n 30` | LED pisca muito rápido e depois faz **2 piscadas/s**; no boot seguinte o fim do `journalctl -b -1` mostra o desligamento (`Reached target Shutdown`/`Power-Off`) e não há `recovery complete` do ext4. Anotar o tempo: `ESPERA_DESLIGAR_MS` (25 s) tem de ser maior | Só desligar a chave com as 2 piscadas/s (ou o LED apagado) |
| T16 | Temperatura | `sudo tegrastats --interval 1000 --logfile ~/teg.log` em 15 min de `make carro` (rodas suspensas), MAXN; dedo/termômetro nos XL4016, DRV8833 e bateria depois | CPU/GPU ≤ 70 °C a ~25 °C; XL4016 ≤ 60 °C; bateria ≤ 40 °C ([D-029](decisoes.md)) | Se passar: medir o modo 5 W antes de pôr ventoinha |
| T17 | Massa e CG | Pesar XL4016 (cada), placa da ESP32 montada e as peças do pente; atualizar `mecanica/chassi_v3/fonte/pecas.py`; `make chassi-verificar` | Verificação de CG sem falha; anotar massa, CG, "tomba com" e "empina com" | — |
| T18 | Chassi v3 | Pente e gabaritos ([MONTAGEM.md](../mecanica/chassi_v3/MONTAGEM.md#3-ordem-de-montagem)); depois do corte: medidas, folgas, troca de bateria, trimpot e microSD com o carro montado; câmera de 25° a 65° | Peças reais encaixam nos gabaritos; ≤ 250 × 150 mm medido; troca de bateria < 20 s; nada encosta | `make chassi-cortar` sem erro antes de cortar a chapa |
| T19 | Luz e LEDs | Placa de interface ([roteiro](../hardware/placa_desligar/README.md#instalar-e-testar)); depois `make calibrar-auto` 4 vezes: luz da sala acesa/apagada × luz do robô acesa/apagada (`--sem-leds` não vale para o calibrar: tirar o fio do pino 15) | Luz acende antes da câmera e apaga ao sair; amarelo 1 Hz parado, 4 Hz andando, parado se o programa fecha; com a luz do robô, **contraste (branco − preto) ≥ 60 e varia < 15 entre sala acesa e apagada**; sem reflexo estourado na faixa de baixo da imagem | Medir a corrente da luz (≤ 0,5 A) |
| T20 | Energia | Placa de distribuição ([roteiro](../hardware/placa_distribuicao/README.md#fazer)): continuidade sem bateria; bateria com chave desligada e ligada | Ilhas isoladas entre si; LED verde só com a chave ligada; tensão da bateria nos 2 XL4016 só com a chave ligada; nada esquenta em 5 min com o robô andando (rodas suspensas) | Conferir a faixa do D1 no lado do SW+ antes de pôr a bateria |

**Medir a latência (T11):** com a câmera apontada para o LED da ESP32, enviar o comando que acende o LED e contar quantos quadros se passam até a imagem mostrar o LED aceso. Outra forma: filmar o robô e a tela juntos com um celular em câmera lenta.

## Registro de resultados

Preencha uma linha por ensaio. O arquivo de log/vídeo fica em `dados/`; cite o nome.

| Data | ID | Resultado | Medições | Arquivo em dados/ | Responsável |
|---|---|---|---|---|---|
| 09/11/2026 | Nível 1 | OK (35/35) | algoritmo 0,5–0,75 ms no PC | — | — |
| 21/11/2026 | T01 | OK | câmera 60 fps, 3,8 ms por quadro; Jetson ↔ ESP32 OK (`make bancada`) | `dados/logs/` | — |
| 21/11/2026 | T04 | OK pelo P4 | pelos pinos 5 V do J41 com fio jumper a Jetson desligava no boot; pelo plug P4 funcionou | — | — |
| 21/11/2026 | T05 | OK | as duas rodas giravam ao contrário: `INVERTER_E = true`, `INVERTER_D = false` | — | — |
| 21/11/2026 | Movimento (só ESP32) | OK | giro de 360° no chão: 60 % por 2,0 s | — | — |
| 22/11/2026 | Pista (chão) | **Falhou** | 28 corridas armadas, todas curtas; quase todas terminaram em "linha perdida"; 20–100 % dos quadros com cruzamento falso; limiar oscilando de 40 a 189 (calibração com contraste 40); **encoder esquerdo = 0 em todas**; bateria 12,5 → 11,8 V sem queda nos arranques; 60 fps, 3,7 ms, maior travada 125 ms | `20261122_*.csv` (backup do cartão) | — |
| 28/11/2026 | Calibração (monitor) | OK | branco 157, preto 56: **contraste 101** (era 40), exposição automática; empurrando: linha em 100 % dos quadros | `20261128_181*.csv` | — |
| 28/11/2026 | T05/T07 (rodas no ar) | Sentido OK; **encoder E falhou** | firmware v2 OK; as duas rodas giram para a frente (confirmado pela equipe); `make movimento --armar`: FRENTE 1,5 s a 40 % → D = +4694; GIRO 2 s a 60 % → D = −9390; RÉ → D = −4565; **E = 0 em tudo** (como em 22/11). ≈ 3130 pulsos/s a 40 % sem carga | fotos do terminal | — |
| 28/11/2026 | T15 (desligar pela largada) | OK | o programa saiu às 18:59:14 e o journal termina em `Reached target Shutdown` / `Power-Off` às 18:59:25 (**~11 s**; a ESP32 espera 25 s para as 2 piscadas). LED: pisca muito rápido e depois 2 piscadas/s (confirmado pela equipe). Boot seguinte sem recuperação do ext4 | `20261128_185832.csv`, journal | — |
| 28/11/2026 | Pista de testes | 1ª volta OK até o fim | largada → SEGUINDO (\|erro\| < 0,15, 60 fps, 3,8 ms) → AVANCANDO → PARADO "fim da linha" → desarmou. O "DESARMADO" no meio de outra volta foi o botão apertado pela equipe. Posição no box: a anotar. Bateria 10,98 V (~22 %): carregar | fotos do terminal | — |
| 04/12/2026 (competição, 8) | Pista teste com D-079 a D-081, 2 voltas | Não terminou | Organização confirmou: pode fazer a curva antes; o que vale é não sair da linha. Volta 1: 522 cm em 36 s; volta 2: 225 cm, perdeu a linha virando à esquerda num grampo. Em 86 % dos quadros de busca a linha estava na imagem, atravessada na diagonal (larga em todas as faixas, foto 0106) e era descartada; a busca inverteu para o lado errado. Roda de dentro oscilando 0,000–0,012 zerava a conta da D-080 (1,2 s travado). Girando em volta da roda direita freada com a esquerda a 0,75, o encoder andou 0,03 cm em 1,7 s. Correções na D-082 | `20261204_173906.csv`, fotos | — |
| 04/12/2026 (competição, 7) | Pista teste, 3 largadas (versão do código não registrada no log) | Não terminou | voltas 2 e 3: 12 e 23 perdas de linha, todas as buscas para a direita, pararam por linha perdida (1469 e 3098 cm pelo encoder; a 3ª com distância inflada por roda patinando) | `20261204_171716.csv` | — |
| 04/12/2026 (competição, 6) | Pista teste com D-076, 2 voltas | Não terminou | Freio de entrada funcionou: as 4 saídas de reta rápida (70–81 cm/s) fizeram a curva. Volta 1 chegou às serpentinas (1443 cm, 22 s): travou 6,4 s com E 0,59 / D 0,18 (destravar não agiu) e perdeu a linha depois. Nas 2 voltas, virando para a direita com a linha na borda, ela "pulou" para o trecho vizinho da serpentina e o robô foi atrás (volta 2 morreu assim). Correções na D-077 (desfeita na D-078) | `20261204_163651.csv` | — |
| 04/12/2026 (competição, 5) | Pista teste com D-074, 2 voltas | Não terminou | "o carrinho enlouqueceu". Nas 2 voltas: reta longa da largada a ~85 cm/s (v_reta 0,70, reta 32–40 % do tempo) e grampo para a esquerda aos ~118 cm: com a roda de dentro a 0,15 ele não freou (encoder 60–70 cm/s na curva) e passou direto (fotos 0006–0007); a busca com a roda de dentro na rampa (até 0,30) saiu em arcos rápidos; achou e perdeu a linha 4–5 vezes e parou no box de verdade (fotos 0028–0031, 0057–0066) com ~4 m. Mesmo grampo em 16:05 (roda de dentro em 0 = freio): ~78 → ~10 cm/s em 0,3 s e fez a curva. Correções na D-075 e D-076 (desfeitas na D-078) | `20261204_161947.csv`, fotos | — |
| 04/12/2026 (competição, 4) | Pista teste com D-073 (inclui D-067 a D-072), 2 voltas | Não terminou | "desacelera demais nas curvas": com a roda de dentro em 0 (D-067) o robô TRAVAVA na curva: 15 s parado com E 0,00 / D 0,67 (fotos 0133–0160 iguais, erro −0,081 parado) e, virando à direita, a roda esquerda patinava (encoder a 180 cm/s) com a imagem parada. 21,6 s travado na volta 2. Buscas para a esquerda acharam a linha só depois de inverter o lado (D-073 ajudou). Retas ~52 cm/s (12,4 V), reta confirmada 6–9 % do tempo. Correções na D-074 (desfeita na D-078; análise nova na D-079 e D-080) | `20261204_160538.csv`, fotos | — |
| 04/12/2026 (competição, 3) | Pista teste com D-066, 5 largadas (3 do começo, 1 do fim, 1 perto do box) | Não terminou | retas mais rápidas (~40 cm/s). Em todas as perdas de linha nos grampos o comando já estava no limite (E 0,15 / D 0,60) por 0,3–0,8 s: virava tarde e fraco. Do começo: passou reto no grampo antes do logo do Senac com a escrita "Engenharias" e seguiu as letras (fotos 18–32). Perto do box: perdeu a linha no grampo e, girando, ficou de frente para o box preenchido sem reconhecê-lo (fotos 0172–0176). Correções na D-067 e D-068 | `20261204_133233.csv`, fotos | — |
| 04/12/2026 (competição, 2) | Pista teste da competição com D-065, 3 voltas (a 3ª no meio da pista) | Não terminou | 1ª: box falso num grampo logo depois de achar a linha em −0,97 e ficou 8 s a 0,09 sem sair do lugar; 2ª e 3ª: perdeu a linha virando à esquerda e o giro de busca não girou: com a roda esquerda mandada em ré (até −0,90) o encoder dela não se mexe (em casa, 03/12: −5,7 cm/s a −0,39). Nas curvas fechadas a roda de fora ia a 0,86 (reta 0,49): "acelera na curva". Retas ~38–40 cm/s. Correções na D-066 | `20261204_130240.csv`, fotos | — |
| 04/12/2026 (competição) | Pista oficial, 1ª volta (v_max 0,40; calibração parada; o `make calibrar-auto` travou ao abrir a câmera e foi interrompido) | Não terminou | começo bom (~38 cm/s nas retas); 13 perdas de linha nas curvas fechadas; de ~19 s em diante quase não andava (8 a 12 cm/s nas retas com a mesma força; ~3 cm/s numa curva suave por 14 s e 1,6 cm/s seguindo reto a 0,15). No fim, saindo de uma curva fechada para a direita, seguiu reto vendo a pista à direita até parar. Correções na D-065 | `20261204_124248.csv`, fotos | — |
| 04/12/2026 | Pista da equipe, câmera nova, alinhamento e calibração refeitos, 1 volta | **Sem nenhum erro de decisão**; lenta | trajeto todo certo, parou no box (4 cm atrás, 6 na frente; roda direita 0,5 cm fora, 3 cm à esquerda). Lenta: ~5 s travado em curvas com a bateria a 10,9 V. D-060 | `20261203_230623.csv` | — |
| 04/12/2026 | Câmera inclinada mais para baixo: distância cega | Medido | a fita atravessada some da imagem com a borda de trás a **14 cm** do eixo (a da frente a 12 cm; a medida de 03/12, 14,3 cm, era até o **meio** = ~15,3 cm até a borda de trás): a imagem começa ~1,3 cm mais perto → `avanco_cm` 24,8, `box_cm` 29,5 (a confirmar); refazer `make alinhar` | — | — |
| 04/12/2026 | Foto da equipe: linha reta à frente, robô virando à direita | Causa achada | 3 de 4 faixas na reta (longe +0,14); a de baixo no pedaço da fita curva (perto +0,71). Correção na D-059 | foto enviada | — |
| 03/12/2026 (noite, 5) | Pista da equipe com D-057, 3 voltas | 2/3 até o box | largada antes do cruzamento resolvida; na 3ª, depois de ~2 s seguindo reto num cruzamento, a faixa de baixo pegou o pedaço curvo da fita atravessada e ele virou para o outro caminho. Correção e `make decisoes` na D-058 | `20261203_214826.csv`, fotos | — |
| 03/12/2026 (noite, 4) | Pista da equipe com D-056, 3 voltas | Falhou | 1ª e 2ª: largando logo antes de um cruzamento, pegou um pedaço da fita atravessada e deu meia volta; 3ª: virou à direita num cruzamento. D-056 desfeita e largada corrigida na D-057 | `20261203_213714.csv`, fotos | — |
| 03/12/2026 (noite, 3) | Pista da equipe com D-055, 3 voltas (pista alterada entre as voltas) | **2/3 completas e paradas no box** | 1ª e 2ª: box reconhecido (420 e 431 cm). 3ª: na curva nova de 90°, a linha cruzava outra fita e continuava reta; ele seguiu reto (regra do cruzamento) e voltou ao início. Salto menor na D-056 | `20261203_211907.csv`, fotos | — |
| 03/12/2026 (noite, 2) | Pista da equipe com D-054 e câmera alinhada (+0,10 a +0,12), 4 voltas | 1/4 ótima | 1ª: completa, mas não reconheceu o box (chegou deslocado e torto) e parou um pouco à direita. 2ª–4ª: loop / voltou ao início numa região com S, X e trechos próximos (faixa de cima presa num braço durante o giro). Correções na D-055 | `20261203_210657.csv`, fotos | — |
| 03/12/2026 (noite) | Pista da equipe com D-053 (3 voltas); robô com 697 g | 1/3 boa até o box | 1ª: saiu da pista (espaçamento da pista; a equipe corrigiu). 2ª: boa, parando um pouco nas curvas, mas o box piscou ao chegar torto e ele seguiu a lateral para fora. 3ª: num X em ângulo seguiu o braço do X e voltou ao início. Câmera levemente virada. Correções na D-054 | `20261203_204658.csv`, fotos | — |
| 03/12/2026 (tarde) | Pista nova com D-052 (3 voltas) | 1ª completa; 2ª e 3ª cortaram caminho | 1ª: 510 cm até o box, parou um pouco numa curva mas saiu sozinho. 2ª e 3ª: pegaram outro trecho da pista depois de perder a linha (270 e 199 cm) e pararam tortas no box (roda direita na lateral). Correções na D-053 | `20261203_165130.csv`, fotos | — |
| 03/12/2026 | Pista nova (lona/papel sobre piso escuro), chassi novo | Falhou | parou em curvas (v caía a 0,10 e a roda de dentro a 0,02; nem o destravar tirou); numa curva fechada a linha deitada virou "cruzamento" e ele seguiu reto para fora; cabo no canto da imagem. Correções na D-052 | `20261203_163502.csv`, fotos | — |
| 03/12/2026 | Chassi novo: distância cega (`make visao`, tira atravessada) | Medido | **~14,3 cm** do eixo; robô 16,5 cm, eixo a 5,5 cm da traseira → `avanco_cm` 25, `box_cm` 31 (estimado) (D-051) | — | — |
| 30/11/2026 | Pista nova (formato não informado), 4 voltas | Falhou | sem fotos das voltas (limite cheio antes); 2 boxes falsos (linha continuou no centro); travas na largada com PWM ~0,6–0,8 sem o encoder andar e quase sem queda na bateria; avanço a 0,10 se arrastando a ~4 cm/s; giro de busca à esquerda fraco. Correções e conferência de hardware na D-049 | `20261130_174446.csv` | — |
| 29/11/2026 (noite) | Pista com D-047 (3 voltas) | **Parou no box 3/3** | "BOX: RETO" nas 3; parou 36,1–36,7 cm depois de reconhecer a entrada; volta 1: traseira ~1 cm em cima da borda de entrada; voltas 2 e 3: dentro, "perfeito". Voltas 2 e 3 só saíram com um empurrão (8 s paradas com PWM ~0,49; encoder parado). Correções na D-048 | `20261129_181437.csv`, vídeos | — |
| 29/11/2026 (noite) | Pista com D-046 (3 voltas) | **Volta completa 3/3**; não parou no box | reta, 1ª curva (busca à direita, acha em 0,3 s), X, marcas e 2ª curva iguais nas 3 voltas (~5,3 s até o box); no box, a lateral do contorno virou "a linha" e ele saiu pelo canto até a parede. A 0,10 de `v_avanco` andou ~7,5 cm/s (encoder). Correções na D-047 | `20261129_180059.csv`, vídeos | — |
| 29/11/2026 (tarde) | Pista com lados certos, `v_max` 0,40 (3 voltas) | **Seguiu reta, 1ª curva e X**; parou na 2ª curva | sai do lugar bem; 1ª curva: perde a linha, busca à direita e acha em 0,3 s; 2ª curva: correção limitada a 0,07 (v_min × 0,7), linha sai da imagem e o giro de busca para a esquerda não sai do lugar (encoder parado); numa volta a marca "\|" antes da curva virou cruzamento e ele seguiu reto. Correções na D-046 | `20261129_174559.csv`, vídeos | — |
| 29/11/2026 | Teste dos lados (`make movimento --lados`, rodas no ar) | **Lados trocados** | "SO a roda ESQUERDA" girou a direita e vice-versa; no `make movimento` normal o GIRO saiu invertido e o encoder do canal "direito" contou para trás (−8701): ele está na roda esquerda física. `esp32.trocar_motores` = true (D-045). O encoder que não conta é o da roda direita física | foto do terminal | — |
| 29/11/2026 | Reta com `trim` 0,08; placa no multímetro; revisão dos logs e vídeos de 28/11 | **Causa provável achada** | com `trim` 0,08 ("mais força na esquerda") o robô puxou **mais** para a esquerda; a placa tem continuidade em todos os fios. Nos logs, em 4 de 5 voltas o erro cresce enquanto o controle manda virar para a linha; no vídeo da 1ª volta o comando era virar à esquerda e o robô girou à direita: **o robô vira para o lado contrário do comando** (motores nos conectores trocados?). Também: com a linha perdida, "achava" a linha numa faixa só (sombra, canto). Correções e teste 5a na D-045 | `20261128_220820.csv`, vídeos | — |
| 28/11/2026 (noite) | Pista com D-043 (5 voltas) | Falhou | começava seguindo e saía para a **esquerda**; com rodas quase iguais a linha foi a +0,30 em < 0,5 s (motor esquerdo mais fraco); a roda de dentro ia a 0 = freio. 2 voltas pararam em "fim da linha" (saindo da pista). Correções na D-044 | `20261128_220817.csv`, vídeos | — |
| 28/11/2026 (noite) | Pista com PWM 0,25–0,30 | Falhou | arrancava com esforço; nas correções a roda de dentro travava (zona morta) e o robô girava; no X perto da largada pegou o braço do X. Correções na D-043 | `20261128_215201.csv`, vídeo | — |
| 28/11/2026 (noite) | Velocidade no chão (`make movimento --giro 0`) | Medido | 0,18: não sai do lugar (zona morta); **0,25: 35 cm em 2 s = 17,5 cm/s** (D = 1257 pulsos → ~36 pulsos/cm, ~475 por volta da roda); 0,30: D = 1752 (~24 cm/s). Ré mais lenta que a frente | `movimento_*.txt` | — |
| 28/11/2026 (noite) | Pista com D-042 | Não andou | com `v_max` 0,22 / `v_min` 0,15 (abaixo da zona morta) o robô armou e não saiu do lugar; a máscara local com janela de 41 px perdia o trecho de baixo da linha. Calibração nova com a luz: branco 148, preto 68 (contraste 80), exposição 6 ms, ganho 1 | `20261128_214405.csv` | — |
| 28/11/2026 (noite) | Pista, 5 voltas | **Falhou** | girava no próprio eixo logo após a largada. Causa: cantos da lente e sombras viravam "linha" (limiar único) + roda de dentro dando ré. Correções na D-042 (limiar local, sem ré, mais devagar). A luz da câmera já estava montada | `20261128_210340.csv`, vídeos | — |
| 28/11/2026 | Câmera (distância cega) | Medido | a linha atravessada some pela borda de baixo a **19,9 cm** do eixo no centro e **18,6 cm** nos cantos (lente grande-angular: linhas retas atravessadas aparecem em arco) → `avanco_s` 0,35 → 0,5 s | — | — |
| 27/11/2026 | Logs do cartão | Analisados | ver "Achados dos logs do cartão" abaixo | backup de 25/11 | — |

| | | | | | |

## Achados dos logs do cartão (backup de 25/11, analisado em 27/11)

Fonte: `syslog`, `kern.log` e `wtmp` de junho a 22/11, CSVs de 21–22/11, `dumpe2fs`. Jetson Nano 4 GB, **carrier B01**
(device tree `p3449-0000-b00`), L4T R32.7.1 (JetPack 4.6.1), modo **5 W**; câmera na porta **CAM1** (I2C 8).

| Achado | Evidência | O que foi feito / fazer |
|---|---|---|
| Os 9 boots de novembro terminaram por corte de energia | `wtmp` sem registro de shutdown (em setembro havia); 7 trechos de bytes NUL no syslog; "recovery complete" no boot seguinte | Desligar pelo `shutdown` (ou o botão) antes da chave |
| Cartão **íntegro** | nenhum erro de ext4 ou de mmc; `e2fsck` em 25/11 deixou `clean` | — |
| Um corte apagou uma corrida inteira | `20261121_204647.csv` só com o cabeçalho | Log com flush/fsync periódico (27/11) |
| Sem bateria de relógio: horário volta a cada boot | horários fora de ordem entre boots | Nomes em `dados/` podem repetir/enganar sem internet |
| Jetson desligou no boot pelos pinos 5 V do J41 | 2 boots de 21/11 terminam com ~34 s de uptime | Já resolvido: alimentação pelo P4 |
| Sobrecorrente (`soctherm: OC ALARM`) só em setembro | 1.361 alarmes em 8–9/09, nenhum em novembro | Ficar em 5 W: 60 fps com 3,7 ms por quadro |
| Câmera não detectada em 2 boots; falha de transmissão em 04/11 | `probe failed -121` nas duas portas; `waitCsiFrameStart timeout` | Prender o cabo flat; `make preparar-jetson` confere a câmera |
| CAM0 vazia gera erros de "Sensor could not be opened" | a cada abertura da câmera | Inofensivo (a câmera da CAM1 funciona) |
| **gpsd e ModemManager pegavam a `/dev/ttyUSB0`** | `gpsd_control(action=add, arg=/dev/ttyUSB0)` a cada conexão da ESP32 | `make preparar-jetson` mascara os dois. Em 28/11, com os dois mascarados, a 1ª abertura ainda veio embaralhada uma vez: o gpsd não era a (única) causa; o reabrir em 9600 do `abrir_porta` continua resolvendo |
| USB da ESP32 só conecta na 3ª tentativa | `device not accepting address, error -71` em toda conexão | Cabo USB curto e bom |
| Journal só na memória | sem `/var/log/journal` | `make preparar-jetson` (persistente, grava a cada 15 s) |

