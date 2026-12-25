# 11 — Testes controlados (robô sem cabo)

Compara condições de controle numa pista fixa, com a ordem sorteada. Decisão e motivos: [D-108](decisoes.md).
O robô **só anda pelo botão**. O programa roda solto do SSH: pode tirar o cabo de rede e fechar o terminal.

## 1. Os testes

| `TESTE=` | Pista | Condições | Corridas |
|---|---|---|---|
| `ensaio` | nenhuma: **rodas no ar**, câmera vendo a linha | as 7 de `u` | até 21; só para conferir botão, gravação e cabo solto. Não entra na análise |
| `u_piloto` | módulo A (reta + U para a direita) | 7 das 8 de `u` | 2 baterias de 7 = 14 |
| `u` | módulo A | as 7 do piloto (sem limite; limite só perto do U 0,35 / 0,45 / 0,55 / 0,65; limite na pista toda 0,45 / 0,55) + limite perto do U 0,75 | 12 baterias de 8 = 96 |
| `u2` (no lugar do que falta do `u`) | módulo A, mesma marca do `u` | igual ao `u`, sorteio novo, depois do reparo do motor direito ([D-114](decisoes.md)) | 12 baterias de 8 = 96 |
| `posicao` (depois do `u2`) | módulo A, mesma marca do `u` | limite 0,45 antes do U começando 0, 30, 60, 75 e 90 cm atrasado ([D-112](decisoes.md)) | 8 baterias de 5 = 40 |
| `busca` (depois do `posicao`) | módulo A, mesma marca do `u` | sem limite; a busca pela linha vira de lado em 1,2 s ou nunca ([D-116](decisoes.md)) | 10 baterias de 2 = 20 |
| `velocidade` (conferência, não é resultado) | módulo A, mesma marca do `u` | só local 0,45; 3 largadas antes de um teste, depois `make teste-situacao TESTE=velocidade` ([D-117](decisoes.md)) | 3 por vez, até 30 |
| `serpentina_piloto` | módulo B (serpentina) | as 5 de `serpentina` | 2 baterias de 5 = 10 |
| `serpentina` | módulo B | 60 quadros/s; 40 e 30 quadros/s com e sem a correção por atraso | 12 baterias de 5 = 60 |

Cada bateria tem cada condição uma vez, em ordem sorteada. A tela mostra só o número da largada, nunca a condição.
As distâncias em `jetson/config/experimentos/*.json` são em cm **do encoder** (1 cm real = 1,165 cm do encoder, medido por
vídeo na [D-110](decisoes.md)) e valem para a pista abaixo. **Pista com outra medida: corrigir antes da 1ª largada.**

### Pista montada (22/12/2026)

Chapa branca de 275 × 185 cm com os dois módulos lado a lado, medida pela foto (±1 cm; confere com o projeto).

| | U | Serpentina |
|---|---|---|
| Largada | **frente do robô encostando na ponta livre da fita** (como nas 8 corridas boas do piloto) | eixo das rodas a 23 cm da borda da chapa, na ponta sem box |
| Reta até a curva | 181 cm do eixo | 39 cm do eixo |
| Portão de saída | risco a 110 cm da ponta livre, na perna do box; na perna da largada, o mesmo risco = voltou pela entrada | 30 cm antes do box |
| Passou | a frente do robô cruzou o portão de saída | idem |

Os boxes pretos não param o robô: ele para pela distância, antes deles (o reconhecimento do box fica desligado). O que a
roda anda procurando a linha não entra nessa distância ([D-109](decisoes.md)).

## 2. No começo do dia (com o cabo)

```bash
cd ~/Robocar && make teste TESTE=u_piloto
```

1. O robô pode estar em qualquer lugar. **Rodar o comando não faz o robô andar.**
2. `ESPERANDO A ESP32`: a Jetson não acha a ESP32 no USB. Encaixe o cabo entre as duas; o programa segue sozinho.
   Espere `PRONTO: camera e ESP32 OK ... PODE TIRAR O CABO.`
3. Tire o cabo e leve o robô para a pista. O programa continua.

## 3. Cada corrida

1. Robô na marca. Espere **3 s parado**: ele calibra preto e branco ali (D-062). Se a câmera não vê a linha ou ele não
   calibrou nesse lugar, o botão não o faz andar e a largada não conta: ajeite, espere 3 s e aperte de novo.
2. Comece o vídeo e diga o número da largada: 1, 2, 3… (cada vez que o botão faz o robô andar conta uma).
3. Aperte e solte o botão. Ele para sozinho no fim do trecho, ao perder a linha ou por tempo.
4. LED piscando devagar: pronto para a próxima.

* **Errou, conta.** Perder a linha ou voltar pela entrada é resultado: não repita.
* **Largou errado** (torto, alguém esbarrou): aperte o botão nos primeiros 80 cm (serpentina: 25 cm). A mesma condição
  volta na próxima largada. O número segue contando: a repetição é a largada seguinte.
* **Não saiu do lugar** em 4 s: ele para sozinho e a condição volta na próxima largada. Travou 2 vezes seguidas: pare e confira
  as ligações do motor que não gira ([D-113](decisoes.md)); não adianta insistir.
* **Esbarrão depois disso:** a corrida conta no robô; anote o número da largada para ser descartada na análise.
* **Trocou a bateria ou desligou:** conecte o cabo e rode o mesmo comando. Ele continua de onde parou.
* **Acabaram as corridas:** o botão não faz mais o robô andar.

## 4. Conferir e copiar

```bash
cd ~/Robocar && make teste-situacao TESTE=u_piloto
```

Mostra a próxima largada e a hora, o tempo e o motivo da parada das últimas 25. Para fechar o programa: `make teste-parar`.

No PC (só lê o cartão):

```bash
scp -r blitz@blitz-desktop.local:Robocar/dados/experimentos ./experimentos
```

## 5. O que fica gravado em `dados/experimentos/<teste>/`

| Arquivo | Conteúdo |
|---|---|
| `congelado.json` | parâmetros efetivos de cada condição e o commit. Depois da 1ª largada, mudar parâmetro dá erro |
| `agenda.csv` | a ordem sorteada (**não abrir** antes de terminar) |
| `eventos.jsonl` | uma linha por largada e por fim: condição, hora, bateria, calibração, duração, distância, motivo, situação |
| `corridas/L001.csv` | log por quadro da largada 1 (colunas em `registro.py`) |
| `corridas/L001.avi` | os quadros crus da largada 1: um quadro por linha do CSV (o tempo certo é o do CSV) |
| `tela.txt` | saída do programa |

`situação`: `feita` conta; `cancelada` (botão no começo) e `interrompida` (a energia ou a ESP32 caiu) se repetem. Se o
robô passou pelo portão certo ou voltou pela entrada, só o vídeo externo diz.
