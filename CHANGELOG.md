# Histórico de versões

Formato: [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Versões no formato MAIOR.MENOR.CORREÇÃO.

## [Não lançado]
### Documentado (26/12/2026, D-118: resultado do `busca`)
- Correção: a folga à frente do U é de 46 cm; os 37 cm são do meio do U até a borda lateral.
- Sem a busca virar de lado, 10 de 10 corridas sem limite completaram o U; virando em 1,2 s, 1 de 10. Tempo do trecho com a curva medido por vídeo.
### Adicionado (25/12/2026, D-117: conferência de velocidade)
- `make teste TESTE=velocidade`: 3 largadas para saber se o robô está com a força normal; `make teste-situacao TESTE=velocidade` dá a nota. 1 teste novo (301).
- D-116 corrigida: em 7 das 14 saídas, as mais rápidas, uma roda também cai da placa.
### Adicionado (25/12/2026, D-116: por que o robô sai da pista)
- `u2` (96 corridas) e `posicao` (40) completos. Nas 14 saídas, a busca pela linha virou de lado em 1,2 s com a linha já no canto da imagem.
- `make teste TESTE=busca`: 20 corridas sem limite, com a busca virando em 1,2 s ou nunca. Só parâmetro. 1 teste novo (300).
### Documentado (24/12/2026, D-115: `u2`, baterias 1 a 6)
- 48 corridas sem nenhuma trava, mas com perda de força durante a sessão. Conferir as rodas e o cabo USB na frente da câmera antes da largada 49.
- 25/12: com o apoio limpo e lubrificado a seco, as baterias 7 a 9 voltaram à velocidade normal, sem queda; o `u2` está em 72 de 96.
### Adicionado (24/12/2026, D-114: teste do U repetido)
- `u2`: o teste do U do zero depois do reparo do motor direito, com os mesmos parâmetros e sorteio novo. Os dados do `u` ficam intactos.
### Documentado (23/12/2026, D-113: mau contato no motor direito)
- Teste do U, 2ª sessão: 32 de 96 corridas valem. As travas são mau contato, não calor. A roda direita está no lado "MOTOR E" da placa (J10, U2, J2): corrige a D-111. Regra para achar corrida com motor morto em movimento.
- 24/12: por que os lados estão trocados (placa montada com o USB para a frente, girada 180° em relação ao desenho) e registro do
  reparo das soldas do motor direito antes da largada 66.
### Adicionado (23/12/2026, D-112: teste do erro de posição)
- `make teste TESTE=posicao`: o limite antes do U começa 0 a 90 cm atrasado, para medir quanto erro de distância a freada aguenta. 40 corridas na pista do U, sem código novo. 1 teste novo (298).
### Documentado (23/12/2026, D-111: largadas travadas)
- Teste do U, 1ª sessão: 16 de 96 corridas valem. Nas 8 largadas que não saíram, a roda direita recebe o comando e o motor quase não puxa corrente, só partindo do zero: seguir com ventilador na largada e pausa maior. Regras de análise: largada travada se repete e é informada à parte; tempo medido a partir de 25 cm do encoder.
### Alterado (22/12/2026, D-110: depois do piloto do U)
- Teste controlado: o robô que não sai do lugar em 4 s para sozinho e a condição se repete. `u` com a condição local 0,75 (96 corridas); `fim_cm` da serpentina 325. Medido por vídeo: o encoder marca 1,165 cm por cm real. 1 teste novo (297).
### Corrigido (22/12/2026, D-109: fim da corrida nos testes controlados)
- `fim_cm` não conta mais o que a roda anda procurando a linha: no ensaio, o robô parou 29 e 52 cm depois do U, antes do portão de saída (60 cm). `procura_cm` no `eventos.jsonl`. 1 teste novo (296).
### Adicionado (22/12/2026, D-108: testes controlados)
- `make teste TESTE=<nome>` (+ `teste-situacao`, `teste-parar`): corridas numa pista fixa com a condição sorteada por bateria, sem cabo e só pelo botão. Continua de onde parou depois de desligar; roda solto do SSH. Definições em `jetson/config/experimentos/` (`u`, `serpentina` e os pilotos). Cada corrida tem CSV e quadros próprios em `dados/experimentos/`. Passo a passo em `docs/11_testes_controlados.md`.
- Opção `experimento.cadencia_hz` (0 = desligada): imita a Jetson lenta da D-088.
- 12 colunas novas no log CSV (teto antes e depois das zonas, fator de tempo, severidade, parcelas de `u`, lado da busca, tempos). Os comandos dos motores não mudam. 15 testes novos (295).
### Documentado (05/12/2026, D-107: ziguezague na saída das curvas)
- `controle.kd` 0,15 (máximo) / 0,12 (reserva) por `--ajuste`: o ziguezague na saída das curvas é o robô passando do ponto pelo atraso de ~0,13 s; no simulador, −11 % no tempo e menos perdas de linha; nas detecções reais a direção não trepida.
### Documentado (05/12/2026, D-106: perfis de teste do 2º round)
- Três perfis por `--ajuste`, sem código novo: teste 1 (por trechos + busca pela memória + âncora), teste 2 (limite: freia mais perto do U e do grampo, entra no U a 0,45, busca a 1,0) e máximo (roda de fora até 1,0 fora do U e do grampo, curvas mais rápidas, busca para a direita quase no lugar). Reserva "tranquilo": o 1º round + freio do grampo + saída para a reta longa + roda de fora até 1,0 só onde a linha nunca sumiu. "Virar antes do U" ficou de fora: o robô já vira no limite antes de perder a linha ali.
### Adicionado (05/12/2026, D-104/D-105: busca pela memória e encoder acertado no U)
- Opções `controle.buscas_memoria` / `busca_memoria_v` (desligadas): onde a linha sempre some, girando para o lado de sempre (com a imagem concordando), a roda de fora da busca fica na velocidade da virada desde o início, em vez de cair para `v_busca` 0,40 e subir na rampa. Opção `controle.ancora_busca` (desligada): na 1ª busca na janela do U, a distância passa a valer a posição medida (985 cm); coluna `dist_pista` no log. 4 testes novos (280).
### Adicionado (05/12/2026, D-103: trecho lento no grampo)
- Opção `controle.zonas_lentas` (`[[de, ate, v], ...]`, desligada): outros trechos lentos pela distância do encoder, como a zona lenta do U. Perfil do 2º round: 0,45 de 1355 a 1500 cm, no grampo do fim da reta, onde a linha sumiu em 7 de 8 voltas chegando a ~90–130 cm/s e não sumiu a ~73 cm/s. Tabela do perfil por trechos em `docs/decisoes.md`. 1 teste novo (276).
### Adicionado (05/12/2026, D-102: saída de curva para reta)
- Opções `controle.saidas_reta`, `saida_sev_decai` e `saida_reta_confirma_s` (desligadas): na saída de uma curva para uma reta (pista conhecida), a severidade segura cai mais rápido e a reta confirma mais cedo. Na saída para a reta longa a reta confirmava 0,35–0,81 s depois da curva. 1 teste novo (275).
### Adicionado (05/12/2026, D-101: 2º round)
- `controle.zonas_rapidas` aceita, opcionais, `v_max` e `roda_fora_max` da zona (`[de, ate, v_min, severidade_max, v_max, roda_fora_max]`): mais rápido só nos trechos onde a linha nunca sumiu. Perfis "acelere mesmo" e "do meio" para o 2º round em `docs/decisoes.md`. 1º round: 34,7 e 35,3 s. 1 teste novo (274).
### Adicionado (05/12/2026, D-100: volta mais rápida)
- Opção `controle.zona_lenta_fora_max` (desligada; branch `claude/volta-rapida`): teto da roda de fora no trecho lento do U. Perfil otimista por `--ajuste`: roda de fora até 1,0 e `giro_max` 0,5 fora do U (na volta de 32,8 s o robô passou 12,3 s virando no limite com a de fora em 0,8), `v_max` 0,75, `severidade_max` 0,8, `v_reta` 1,0, `box_cheio_cm` 13. A D-099 testada às 12:49 custou ~4 ms por quadro na Jetson e fica desligada. 1 teste novo (273).
### Adicionado (05/12/2026, D-099: olha mais alto quanto mais rápido)
- Opções `controle.antecipa_v_de`, `antecipa_v_ate`, `antecipa_v_peso` e `antecipa_v_zona` (desligadas; branch `claude/antecipa-velocidade`): acima de `antecipa_v_de`, o desvio da linha nas sub-faixas acima da área analisada (`visao.antecipa_*`) entra na severidade, olhando mais alto quanto mais rápido, só freando. Para frear antes do grampo do fim da reta de 1330–1430 cm, onde a linha some em todas as voltas. A visão devolve `antecipa_perfil`; coluna `antecipa_v` no log. Backup da volta de 33,7 s na branch `claude/backup-volta-3370`. 6 testes novos (272).
### Adicionado (05/12/2026, D-098: busca para onde a linha vai)
- Opção `controle.busca_lado_longe` (desligada; ligada por `--ajuste` na tomada 2, branch `claude/tomada2-giro`): com a linha sumindo atravessada (a de perto a até `busca_lado_longe_perto` 0,35 do meio, a de longe do outro lado e mais longe), a busca gira para o lado da de longe. Às 11:54 a busca foi pelo lado da de perto e o robô ficou 6,5 s girando no mesmo lugar.
### Alterado (05/12/2026, D-097: tomada 1 mais rápida)
- Opção `controle.zonas_rapidas` (curvas moderadas mais rápidas por distância do encoder). Tomada 1 do `make competicao`: 0–280 e 420–680 cm com `v_min` 0,32 e `severidade_max` 0,85; 1600–2100 cm com 0,35 e 0,95 (os trechos onde a linha tem mais folga nas voltas boas). 1 teste novo (263).
### Alterado (05/12/2026, D-096: competição)
- `make competicao` (`jetson/servico/competicao.sh`): tomada 1 = controle da volta de 35,0 s + trecho lento antes do U do fim da reta longa (`controle.zona_lenta_*`: 0,40 de 780 a 1060 cm do encoder), e o programa termina quando ela acaba (`--uma-largada`); tomada 2 = o código exato da volta de 37,7 s (88ccb3e + `v_reta` 0,75 + `roda_fora_max` 0,7) numa cópia em `~/Robocar-segura`. A tomada 1 da D-095 sai. 2 testes novos (262).
### Alterado (05/12/2026, D-095: tomada 1 pelos dados do U)
- Tomada 1 do `make competicao`: `v_reta` 0,75 (a 0,9 o robô chegava no U a ~100 cm/s; acima de ~89 cm/s a busca errou 6 de 7), freio ao sair da reta (`fora_saida_reta_s` 0,5), curva fechada com a de fora até 1,0 e a direita dando ré até −0,3, busca forte girando quase no lugar para a direita (`busca_roda_dentro` −0,5). Tomada 2 (`config.json`) sem mudança. 1 teste novo (260).
### Adicionado (05/12/2026, D-094: duas tomadas)
- `make competicao`: a 1ª largada é a tomada 1, "tudo ou nada" (`--tomada1`: velocidades da volta de 35,0 s, roda de fora até 1,0 e roda direita dando ré até −0,3 na curva fechada, busca forte); da 2ª largada em diante (botão de novo), a tomada 2, segura: o `config.json`, que volta à volta de 37,7 s (`v_reta` 0,75, `roda_fora_max` 0,7). Opção nova `controle.re_so_direita`. Backup do código da volta de 37,7 s na branch `claude/backup-volta-3770`. 6 testes novos (259).
### Alterado (05/12/2026, D-093: curva fechada vista antes)
- `config.json` volta ao passo 3 de 04/12 (`v_reta` 0,9, `roda_fora_max` 0,8, freio da roda de fora desligado). Opção nova, desligada: `visao.antecipa_de` (testar com 0,25) segue a linha acima da área analisada e `controle.antecipa_peso` (testar com 1,0) freia quando ela já está fora do meio lá em cima; o rumo não muda. Coluna `antecipa` no log e na tela. 5 testes novos (253).
### Alterado (05/12/2026, D-092: freio da roda de fora)
- `controle.fora_saida_reta_s` 0,5 ligado no `config.json` (volta completa em 36,6 s com ele). Opção nova `controle.fora_saida_cm_s` (desligada; testar com 70): o freio vale também depois de andar quase reto acima dessa velocidade pelo encoder, sem precisar de reta confirmada. 1 teste novo (248).
### Corrigido (05/12/2026, D-091: curva do fim da reta longa)
- `config.json`: `controle.v_reta` 0,9 → 0,75 e `roda_fora_max` 0,8 → 0,7 (com bateria cheia o passo 3 perdeu a linha no fim da reta longa e voltou por outro trecho; com estes valores completou em 37,7 s). Opção nova `controle.fora_saida_reta_s` (desligada; testar com 0,5): logo depois de uma reta, virando forte, a roda de fora fica em até 0,45 para frear o embalo. 2 testes novos (247).
### Alterado (05/12/2026, D-090: velocidade, passo 3)
- `config.json`: `controle.v_max` 0,65, `severidade_max` 0,7, `reta_sev` 0,2, `v_reta` 0,9, `roda_fora_max` 0,8: a volta mais rápida de 04/12 (box em 35,0 s, contra 49,5 s às 20:58). Cópia na branch `claude/backup-volta-2140`. Premissas de 2 testes ajustadas (245).
### Alterado (05/12/2026, D-089: velocidade, passo 2)
- `config.json`: `controle.v_max` 0,6, `severidade_max` 0,6, `reta_sev` 0,18, `v_reta` 0,8. A volta de 21:30 com o passo 1 foi boa (box em 44,8 s, contra 49,5 s às 20:58). O aviso de Jetson lenta não dispara mais ao abrir o programa.
### Corrigido (05/12/2026, D-088: Jetson lenta)
- Com os quadros chegando devagar (Jetson ocupada: 34–38 fps e 19 ms por quadro às 21:13 e 21:19, contra 60 fps e 8 ms às 20:58), o robô ziguezagueava e perdia a linha. Agora a correção e a velocidade acima de `v_min` encolhem na proporção (`controle.quadro_ref_s` 0,0185, `quadro_fator_min` 0,5); a 60 fps nada muda. Aviso "JETSON LENTA" no terminal e "LENTA" na tela; `make diagnostico` grava os processos que mais usam CPU. Cópia do código de 20:58 na branch `claude/backup-volta-2058`. 3 testes novos (245).
### Alterado (05/12/2026, D-087: velocidade, passo 1)
- `config.json`: `controle.v_max` 0,5 → 0,55, `severidade_max` 0,4 → 0,5, `reta_sev` 0,12 → 0,16. Na volta de 20:58 a maior reta (fotos 83–93) quase nunca era confirmada como reta (linha parada a ~0,12 do centro) e o robô andava a 0,41. Passos 2 e 3 para testar com `--ajuste` na D-087. Sem mudança de código.
### Alterado (05/12/2026, D-086: box de 17,5 cm)
- `controle.box_cheio_cm` 25 → 17 no `config.json`: o box preto daqui tem 23,9 × 17,5 cm e não há pista depois dele; o robô reconhecia o box e passava dele. Sem mudança de código.
### Corrigido (05/12/2026, D-085: box preto e degraus)
- Box PRETO preenchido (pista de linha preta) reconhecido numa máscara de preto absoluto (`visao.box_escuro_rel` 0,45); a borda dele não conta como linha. Travado num degrau da pista mandando virar, com a imagem parada, o destravar não desiste e dá trancos de 0,15 s com as duas rodas a 1,0 (`controle.destravar_tranco_s`). A condição de tempo mínimo do box cheio, que tinha ido para um comentário na D-082, volta a valer. 4 testes novos (242).
### Corrigido (05/12/2026, D-084: U, giro travado, rótulo)
- No U, com a linha de perto na borda e a de longe do outro lado, vale a de perto (`controle.frente_corta_de` 0,35, `frente_corta_ate` 0,6): o robô não vira mais para o outro braço do U. Girando, a linha parada numa faixa só do lado do giro por 12 quadros também vale (`readquirir_uma_faixa_quadros`): o giro travado não inverte mais para a borda errada. O rótulo da tela mostra para onde o robô vira. 3 testes novos (238).
### Alterado (05/12/2026, D-083: linha preta em fundo branco)
- `config.json` para a pista com as cores do regulamento: `linha_clara` false, `limiar_modo` local, box de contorno (`box_cheio_area_frac` e `box_preenchido_frac` 0). Valores da pista de linha branca anotados em `visao._competicao`. Sem mudança de código (235 testes).
### Corrigido (05/12/2026, D-082: câmera acompanhando a linha)
- Linha atravessada na diagonal (larga em todas as faixas) não é mais dada como perdida (`visao.curva_deitada_sem_base`); o box cheio continua exigindo nenhuma linha fina. Roda de dentro quase parada (≤ 0,05) também conta como freada, e a regra da D-080 vale na busca. `config.json`: mais peso no ponto de longe (`kp` 0,25, `k_frente` 0,60). 4 testes novos (235).
### Corrigido (05/12/2026, D-081: trecho vizinho)
- O robô não troca mais a linha pelo trecho vizinho da serpentina: numa faixa, a linha não pode pular mais que 0,12 da largura da imagem entre dois quadros (`visao.salto_quadro_frac`), e logo depois de a linha sumir pela borda a busca só aceita linha do lado do giro por 0,4 s (`controle.busca_borda_s`). 3 testes novos (231).
### Corrigido (05/12/2026, D-080: travando na curva)
- A roda de dentro freada (0) por mais de 0,6 s passa a 0,10 (`controle.freio_dentro_max_s`, `roda_dentro_apos_freio`): o freio na entrada da curva continua, mas o robô não fica mais 15 s parado girando em volta da roda freada. 2 testes novos (228).
### Corrigido (05/12/2026, D-079: grampos)
- No ápice do grampo a linha inclinada ficava larga na faixa de longe e era descartada como cruzamento: o erro de longe caía para ~0 e o robô endireitava e saía pela tangente (38 das 51 perdas de 04/12). Com `visao.curva_deitada` (competição true), trecho largo de um lado só e não maciço vale como linha. 2 testes novos (226).
### Alterado (05/12/2026, D-078)
- Volta ao código da D-073, a pedido da equipe: D-074 a D-077 e o `make guiado` desfeitos (commit de revert; o histórico fica). 224 testes.
### Corrigido (05/12/2026, D-073: curvas fechadas)
- Busca da linha: até 3 s (`tempo_busca_s`), inverte o lado uma vez em 1,2 s (`busca_inverter_s`) e ganha força mais cedo (`busca_rampa` 1,0/s a partir de 0,15 s). As 6 mortes por "linha perdida" de 05/12 foram buscas esgotando 1,5 s, 5 delas girando para a esquerda. 2 testes novos (224).
### Adicionado (05/12/2026, D-072: física da curva)
- Giro proporcional à velocidade acima de `v_max` (`controle.giro_pela_velocidade`, ω = v·κ): na reta confirmada a 0,70 as curvas abertas não ficam mais largas. Contas de aerodinâmica (desprezível) e de limite de curva na D-072. 2 testes novos (222).
### Alterado (05/12/2026, D-071: cruzamentos na pista oficial)
- Modo para pista com cruzamentos e curvas de linha deitada (`controle.cruzamentos` true + `cruzamento_exige_continuacao` true; desligado no `config.json`: a equipe confirmou que a pista oficial não tem cruzamentos). Só segue reto como cruzamento (ignorando os braços) se a câmera viu a linha continuar acima da faixa larga nos últimos 0,8 s; a linha deitada de uma curva continua sendo curva. Box preenchido não depende mais de `cruzamentos` false. Coluna `cruz_continua` no log. 7 testes novos (220).
### Adicionado (05/12/2026, D-070: velocidade)
- Velocidade pela pista: `controle.v_reta` (competição 0,70) só na reta confirmada (linha até a faixa de longe e perto do meio por 0,25 s); freia pela tendência da faixa de longe (`prever_s` 0,15) e segura a severidade do pico num S (`sev_decai` 1,5/s). Giro de busca com rampa de força (`busca_rampa` 0,8/s até `busca_v_max` 0,75). Coluna `reta` no log; resumo do `make decisoes` mostra a fração em reta. 8 testes novos (213).
### Corrigido (05/12/2026, D-069: pista oficial)
- Box falso: com o box preenchido (`visao.box_preenchido_frac` 0,6 no `config.json`), a borda de entrada só conta com a região acima dela branca e maciça. Nas fotos de 05/12 o logo do Senac, "Engenharias", os grampos e a mão deixaram de ser box; o box continua. 2 testes novos (205).
### Adicionado (05/12/2026, D-068: pista oficial)
- Box preenchido reconhecido de qualquer ângulo, inclusive no giro de busca: mancha branca grande e maciça, sem linha fina à vista, em pista sem cruzamentos (`visao.box_cheio_area_frac` 0,30 no `config.json`, `controle.box_cheio_cm` 25). Não pega o logo do Senac/"Engenharias" (as letras cortam a mancha). Coluna `box_cheio` no log. 7 testes novos (203).
### Alterado (05/12/2026, D-067: pista oficial)
- `config.json` da competição: vira assim que a faixa de longe vê a curva e com mais força (`kp` 0,40, `k_frente` 0,45, `severidade_max` 0,4, `giro_max` 0,45, `roda_dentro_min` 0, `roda_fora_max` 0,70). 2 testes novos (196).
### Corrigido (05/12/2026, D-066: pista oficial)
- Curvas: a roda de fora não passa de `controle.roda_fora_max` (competição 0,60; antes chegava a 0,86, mais rápida que na reta). Busca: `busca_roda_dentro` 0 gira em volta da roda de dentro freada (a roda esquerda não dá ré). Box falso logo depois de uma busca ou com a linha longe do centro (`box_erro_max`, `box_apos_busca_s`). Seguir reto logo depois de uma busca não fica mais a 0,09. 6 testes novos (194).
### Corrigido (05/12/2026, D-065: pista oficial)
- Saindo de uma curva fechada, a ponta da linha perto do centro não faz mais o robô "seguir reto" (vale o pior erro dos últimos 0,4 s, `controle.reto_historico_s`). Pista sem cruzamentos: seguindo reto e vendo a linha de um lado, gira para ela. `config.json`: `v_max` 0,50, `v_min` 0,26, `roda_dentro_min` 0,15, `v_avanco` 0,25 (no piso da pista oficial pouca força não anda). `make decisoes` sem "cruzamento" na pista sem cruzamentos. 5 testes novos (188).
### Adicionado (05/12/2026, D-064)
- `make carro OPCOES="--ajuste controle.v_max=0.5"`: muda parâmetros só naquela execução (repetível). `make decisoes` termina cada volta com um resumo (tempo, distância, velocidade média, perdas de linha, roda travando, como terminou). 4 testes novos (183).
### Alterado (05/12/2026, D-063)
- `make calibrar-auto` espera o botão de largada da ESP32 (robô na pista, sem cabo), desarma na hora (não anda), calibra e salva. `make calibrar-agora` calibra na hora, como antes. 1 teste novo (180).
### Adicionado (05/12/2026, D-062)
- Calibração automática esperando a largada (`visao.calibrar_parado`): parado no ponto de largada, o robô recalibra branco e preto a cada 1 s com o que a câmera vê; não precisa de teclado nem do `make calibrar-auto`. 2 testes novos (179).
### Adicionado (05/12/2026, D-061: pista da competição)
- `visao.linha_clara` (linha branca em fundo preto: imagem invertida, também na calibração), `controle.cruzamentos` (false = pista sem cruzamentos). `config.json` da competição: `linha_clara` true, `limiar_modo` "adaptativo", `cruzamentos` false. Box branco preenchido reconhecido como o de contorno. 4 testes novos (177).
### Alterado (04/12/2026, D-060)
- Primeira volta sem nenhum erro de decisão na pista da equipe. Box: correção para o meio mais firme (`box_kp` 0,6, `box_giro_max` 0,15) e `box_cm` 30,5 no `config.json`.
### Alterado (04/12/2026)
- Câmera inclinada mais para baixo: a imagem começa a 14 cm do eixo (borda de trás da fita; antes ~15,3 cm: a medida de 03/12 era até o meio da fita) → `config.json` `avanco_cm` 24,8 e `box_cm` 29,5 (a confirmar na pista). O alinhamento (`make alinhar`) precisa ser refeito.
### Corrigido (04/12/2026, D-059)
- Visão: as faixas aceitas têm de formar uma linha contínua (no máximo `passo_max_faixas` 2,5 × a altura da faixa para o lado entre vizinhas); senão fica o maior trecho contínuo. Na foto da equipe, o pedaço da fita curva na faixa de baixo deixou de mandar virar (perto +0,71 → +0,14). 2 testes novos (173).
### Adicionado (04/12/2026, D-058)
- `make decisoes` (`linha_do_tempo.py`): linha do tempo das decisões de cada volta a partir do log, com o motivo de cada mudança de estado e aviso quando perto e longe discordam.
- Visão: depois de perder o histórico seguindo em frente (não no giro), a linha é o trecho que mais sobe pela imagem (como na largada): o pedaço curvo da fita atravessada não puxa mais o robô para o outro caminho. 3 testes novos (171).
### Corrigido (04/12/2026, D-057)
- `salto_max_frac` volta a 0,35 (a D-056 piorou). Na largada, a linha é o trecho que mais sobe pela imagem: pedaços de uma fita atravessada logo à frente não são mais seguidos. 1 teste novo (168).
### Alterado (04/12/2026, D-056)
- `visao.salto_max_frac` 0,35 → 0,25: logo depois de um cruzamento a faixa de baixo não pula mais para um pedaço da fita atravessada. Voltas 1 e 2 de 03/12 (noite) completas e paradas no box.
### Corrigido (04/12/2026, D-055)
- Box reconhecido também pelas laterais (borda perto + par esquerda/direita com nada entre eles em 2 faixas): chegando torto ou deslocado ele não seguia mais a lateral. Girando atrás da linha, a visão não usa o quadro anterior, e uma faixa longe da continuação das de baixo é descartada. 2 testes novos (167).
### Corrigido (04/12/2026, D-054: X em ângulo, box piscando, câmera torta)
- Visão: linha + braço de um X em ângulo juntos num trecho só (1,5–2,5 × a largura) não puxam mais o robô para o braço; previsão de cada faixa pela posição no quadro anterior. Box: 2 dos últimos 4 quadros. `readquirir_centro` 0,30.
- `make alinhar` (`alinhar_camera.py`): mede o "meio" de cada faixa com o robô centrado e reto e grava `config/alinhamento.json`; o erro passa a ser medido a partir dele. Log com `box_centro`. 6 testes novos (165).
### Corrigido (03/12/2026, D-053: cortava caminho e parava torto no box)
- Visão: faixa sem histórico usa a faixa mais perto como previsão (não pula para outro trecho). Controle: ao voltar a seguir, girando só vale linha do lado do giro (ou perto do centro) e, depois de seguir reto, só linha à frente (`readquirir_centro` 0,35). Box: corrige para o meio entre as laterais (`box_centro`, `box_kp`, `box_giro_max`). 6 testes novos (159).
### Corrigido (03/12/2026, D-052: travava nas curvas)
- `v_min` 0,22 (também no `config.json`) e `roda_dentro_min` 0,10: o robô não freia até parar na curva. Destravar: depois de 0,3 s, +1,5/s até +0,5, desiste após 1,5 s. Cruzamento só segue reto se o pior erro dos últimos 8 quadros ≤ 0,5 (fim de curva fechada não é cruzamento). 1 teste novo (153).
### Alterado (03/12/2026, D-051: distâncias do chassi novo)
- `config.json`: `avanco_cm` 25,0 e `box_cm` 31,0 (distância cega medida à mão: 14,3 cm; robô de 16,5 cm com o eixo a 5,5 cm da traseira; box de 27 cm).
### Adicionado (03/12/2026, D-050: chassi novo)
- `make distancias` (`calibrar_distancias.py`): fita atravessada a distâncias medidas do eixo → distância cega, alcance de cada faixa, onde a entrada do box é reconhecida e `avanco_cm`/`box_cm` sugeridos para o robô ficar centrado no box. Não mexe nos motores. Roteiro: seção "Chassi novo: o que refazer". 11 testes novos (152).
### Corrigido (30/11/2026, D-049: pista nova)
- Fotos de depuração: periódicas só com o robô andando e limites separados (as da espera enchiam o limite antes das voltas); `make diagnostico` leva 200 eventos e 150 periódicas.
- Box: borda com ≥ 45 % da largura da imagem; linha no centro depois de "entrar" cancela o box (`>>> BOX FALSO`). Destravar volta a valer quando o encoder anda de novo. `v_avanco` 0,15. 7 testes novos (141).
### Adicionado (29/11/2026, D-048: destravar na largada)
- Controle: com as rodas comandadas e o encoder parado por 0,5 s, soma força aos poucos (até +0,3) até o robô se mexer; desiste e avisa se nem assim o encoder andar. `Odometro` soma o movimento de cada encoder. `box_cm` 37,5. Log com `destravar`. 3 testes novos (137).
### Adicionado (29/11/2026, D-047: box)
- Visão reconhece a **entrada do box** (linha termina numa borda perpendicular dos dois lados, sem continuar acima): o robô segue reto sem olhar a linha e para depois de `controle.box_cm` (36 cm, a calibrar) **pelo encoder** (`controle.Odometro`, `pulsos_por_cm` 36). "Fim da linha" também para pela distância (`avanco_cm` 31); `avanco_max_s` de segurança. Log com `box` e `dist_cm`; tela mostra `BOX: RETO` e a distância ao parar. Largura de referência só aprende com a linha seguida. 11 testes novos (134).
### Corrigido (29/11/2026, D-046: parava na 2ª curva)
- Controle: sai `giro_max_frac`; entram `giro_max` (0,35) e `roda_dentro_min` (0,02): a roda de dentro nunca fica abaixo do mínimo e o que falta vai para a de fora (a correção não fica mais presa a 0,7 × v na curva). `v_busca` 0,27 → 0,40 e `tempo_busca_s` 1,0 → 1,5 s (o giro para a esquerda não saía do lugar). Cruzamento só segue reto com `|erro|` e `|erro_longe|` ≤ `reto_max_erro_cruzamento` (0,5). `config.json`: `k_frente` 0,2. 2 testes novos.
### Alterado (29/11/2026, pista com os lados certos)
- `config.json`: `controle.v_max` 0,15 → **0,40** a pedido da equipe (com os lados certos, o robô estava lento para sair do lugar). PWM = 0,18 + 0,82 × 0,40 ≈ 0,51 (~2× a velocidade anterior, estimativa). `v_min` continua 0,10 (curvas).
### Alterado (29/11/2026, D-045 confirmada)
- Teste dos lados confirmou os motores nos conectores trocados: `config.json` com `esp32.trocar_motores` = true. Aviso na `docs/10_placa_unica.md` para ligar certo na placa nova e voltar para false.
### Corrigido (29/11/2026, D-045: robô virando para o lado contrário)
- Logs e vídeo de 28/11: o robô vira para o lado **oposto** ao comando (motores aparentemente nos conectores trocados). Nova opção `esp32.trocar_motores` (padrão false; troca comandos e encoders na Jetson) e `make movimento OPCOES="--armar --lados"` (só a roda esquerda, só a direita, giro para a direita, com aviso na tela) para confirmar. Roteiro: etapa 5a.
- Visão: trecho com espessura média abaixo de 0,4 × a largura da linha não é candidato (rejunte e veios do piso). Controle: com a linha perdida, só volta a seguir com a linha em ≥ 2 faixas por ≥ 2 quadros. 8 testes novos.
### Corrigido (29/11/2026, D-044)
- Controle: roda de dentro nunca a zero (`giro_max_frac` 0,7: 0 era freio na ESP32); termo integral (`ki` 0,3, `i_max` 0,15); `trim` para motor mais fraco no `seguir_linha.py` e no `make movimento --trim`. Roteiro: etapa 5b (teste de reta). 4 testes novos.
### Corrigido (29/11/2026, D-043)
- `controle.compensar_zona_morta`: PWM = 0,18 + 0,82 × comando (0 = freio); velocidades redefinidas acima da zona morta (`v_max` 0,15, `v_min` 0,10, `v_avanco` 0,10, `v_busca` 0,27, `avanco_s` 1,65 s) e ganhos menores (`kp` 0,30, `k_frente` 0,10).
- Visão: nada além de um cruzamento conta como linha (`ignorar_acima_cruzamento`); piso na largura de referência (`largura_ref_min_frac` 4 %). 5 testes novos.
### Corrigido (29/11/2026, zona morta do motor)
- Velocidades acima da zona morta medida (0,18 não arranca; 0,25 = 17,5 cm/s): `v_min` 0,25, `v_max` 0,30, `v_avanco` 0,25, `avanco_s` 1,75 s (≈ 30,6 cm). Limiar local com janela de 81 px (com 41 o trecho de baixo da linha sumia).
### Corrigido (29/11/2026, D-042: robô girando no próprio eixo)
- Visão: novo `limiar_modo` "local" (padrão): pixel comparado com o chão ao redor (mediana, imagem reduzida 4×). Cantos da lente e sombras deixam de virar linha; nas fotos de 28/11 a fração escura caiu de 12–69 % para 5–6 %. 3 testes novos (vinheta, sombra grande, cruzamento e X).
- Controle: `giro_max_frac` (a roda de dentro não dá ré seguindo a linha); mais devagar e suave (`v_max` 0,22, `v_min` 0,15, `v_avanco` 0,18, `v_busca` 0,40, `kp` 0,45, `k_frente` 0,2, `avanco_s` 0,9 s). 1 teste novo.
- `make diagnostico`: leva as fotos dos eventos e as 30 periódicas mais recentes (antes, as 60 primeiras: só a espera antes da largada).
### Alterado (28/11/2026)
- `docs/01_regulamento.md`: respostas da organização (luz própria e esfera permitidas; 250 × 150 é o máximo; box ≈ carro + 1 cm de cada lado ≈ 270 × 170 mm, a confirmar no treino; box e bifurcação sem resposta) e a conta de parada no box (com o v1, 2,4 cm de margem; andar ≈ 30,6 cm depois de a linha sumir). Box da pista de testes: 27 × 17 cm.
### Adicionado (28/11/2026, testes no hardware)
- `robocar/esp32.py`: avisa quando a ESP32 reinicia (o relógio `ms` da telemetria volta) e conta em `reinicios`; 2 testes. Em 28/11 apareceram dezenas de `ESP32: robocar_esp32,v2` seguidas ao abrir o programa.
- Simulação do firmware: janela maior na verificação do LED piscando muito rápido (oscilava às vezes).
- `docs/06_testes.md`: calibração com contraste 101, encoder esquerdo ainda em 0, desligamento pela largada OK (~11 s), 1ª volta na pista de testes até "fim da linha".
### Alterado (28/11/2026)
- `make carro`, `bancada` e `movimento` gravam também a saída da tela em `dados/logs/<alvo>_<data>.txt` (`tee -i`, Python sem buffer); o `make diagnostico` leva as 6 mais recentes. Antes os pulsos dos encoders do `movimento` só ficavam na tela.
### Adicionado (28/11/2026, bateria, D-041)
- `robocar/bateria.py`: % estimada da LiPo 3S e vigia: com a ESP32 em FALHA_BATERIA (< 9,6 V por 2 s) por `bateria.desligar_jetson_s` (30 s), o `seguir_linha.py` **desliga a Jetson** (antes ela seguia puxando ~1 A e a bateria passaria de 9 V). Aviso único abaixo de 9,9 V; tela mostra `bat=11.40 V ~50%`.
- `make bateria` (`jetson/bateria.py`): lê a bateria pela ESP32 sem mandar comando nenhum. 6 testes novos; conferido com uma ESP32 falsa (0 bytes enviados).
### Adicionado (28/11/2026, placa única)
- `docs/10_placa_unica.md` (D-040): requisitos da placa única para quem vai desenhar: blocos (energia com fusível 7 A, motores, ESP32, encoders, botão de largada/desligar, LED de estado grande no GPIO2, lugar reservado da fita), pinagem igual à do `config.h` e pinos livres com cuidados, conectores, correntes, larguras de trilha e testes antes de ligar. Fita de LED no USB da Jetson.
### Alterado (28/11/2026)
- `controle.avanco_s` 0,35 → **0,5 s**: a distância cega medida é 19,9 cm (a linha some da imagem 19,9 cm à frente do eixo); registrada no `docs/06_testes.md`.
### Adicionado (27/11/2026, calibrar com monitor na Jetson)
- `make calibrar` (janela): **E** troca a exposição (auto, 1–8 ms) e **G** o ganho, reabrindo a câmera; o rodapé mostra o contraste **ao vivo** (Otsu) para comparar. A exposição e o ganho escolhidos vão para a `calibracao.json` (também no `--auto`) e o `seguir_linha.py` passa a usá-los (`configuracao.camera_com_calibracao`; o `config.json` tem prioridade). 4 testes novos.
- Aviso dos LEDs do J41 reescrito (não é erro: o painel do J41 não é usado, D-039). Roteiro: seção "Com monitor na Jetson".
### Alterado (27/11/2026, desligar pelo botão de largada, D-039)
- Firmware: depois do pedido de desligar (largada segurada 3 s), a ESP32 espera a Jetson sumir e mais `ESPERA_DESLIGAR_MS` (25 s) e o LED passa a dar **2 piscadas por segundo = pode desligar a chave**; cancela se a Jetson voltar ou não parar em 8 s. Sem mudança no protocolo. Simulação 31/31 (5 novas).
- `make preparar-jetson` instala a regra do sudo do shutdown; `seguir_linha.py` avisa se ela faltar. `instalar.sh` só instala o serviço do botão do J41 com `--botao-j41` (e desliga um instalado antes).
### Adicionado (27/11/2026, logs do cartão da Jetson)
- `docs/09_roteiro_testes.md`: roteiro no hardware **todo pelo SSH**, em 7 etapas (preparar → câmera e distância cega → calibração e exposição → detecção empurrando → serial e watchdog → motores e encoders → pista e box → velocidade), com comando, critério e o que mandar de volta.
- `docs/06_testes.md`: resultado da pista de 22/11 e tabela "Achados dos logs do cartão"; `docs/03_hardware.md`: Jetson B01, JetPack 4.6.1, câmera na CAM1.
- `make diagnostico` leva também as fotos de depuração, o fim do boot anterior, alarmes de sobrecorrente, o estado do gpsd/ModemManager e quem usa a `/dev/ttyUSB0`.
- `make preparar-jetson` (`jetson/servico/preparar_jetson.sh`): mascara gpsd e ModemManager (pegavam a `/dev/ttyUSB0` a cada conexão da ESP32), journal persistente com gravação a cada 15 s, confere dialout, modo de energia, câmera detectada e porta livre. `--desfazer` volta ao padrão. Testado com systemctl falso; shellcheck limpo.
### Adicionado (27/11/2026, trabalhar só pelo SSH)
- `make fotos` / `seguir_linha.py --fotos [SEG]`: sem janela, salva imagem + máscara a cada SEG s e nos eventos (largada, linha sumiu, parou) em `dados/capturas/<data>/`.
- Log CSV com flush a cada 0,5 s e fsync numa thread a cada 2 s: o corte da chave não apaga mais a corrida (o log `20261121_204647.csv` do cartão ficou só com o cabeçalho).
- `camera.trava_balanco_branco` (awblock), junto da trava de exposição que já existia. 7 testes novos (`test_registro.py`).
### Alterado (27/11/2026, seguir a linha: fim da linha, cruzamento e freio)
- Controle: novo estado **AVANCANDO** (D-038). Linha some indo reto (`|erro|`, `|erro_longe|` ≤ `reto_max_erro` 0,25) ou num cruzamento: segue reto a no máximo `v_avanco` (0,25) por até `avanco_s` (0,35 s); a linha voltou → segue; não voltou → PARADO "fim da linha" (box). Na curva continua girando (BUSCANDO). `avanco_s` = 0 volta ao comportamento antigo.
- `seguir_linha.py`: ao parar, mantém zero armado (freio) por `parada.freio_s` (0,5 s) antes de desarmar; antes desarmava na hora e a roda ficava solta. `make metricas` conta "vezes que seguiu reto sem linha". 9 testes novos.
### Alterado (27/11/2026, rodada 2f: chassi para cortar)
- Chassi v4 é o escolhido (D-037). Furos de fixação das peças compradas viram **marcas gravadas** (círculo + cruz) para furar à mão; continuam cortados os que alinham chapas, encaixes e passa-fios. Auditoria do DXF confere e tem teste negativo novo.
- Placa da luz acima do pivô da câmera (orelhas mais altas), com a fita COB na frente e o módulo da luz atrás; cabo `luz` preso na travessa do mastro. 176 × 143 × 181 mm (162 mm com a câmera em 45°), 667 g.
- Placa de distribuição: aviso para **não usar 1N4728** (zener de 3,3 V) no D1; sem 1N5408/1N400x, o D1 fica vazio.
### Alterado (27/11/2026, rodada 2d: energia)
- `hardware/placa_distribuicao/` (`make placa-distribuicao`): placa de distribuição corroída, 32 × 44 mm, face simples (D-036). Bateria → fusível 7 A → chave → SW+ em estrela para os 2 XL4016, VBAT, LED "chave ligada" e diodo de proteção contra bateria invertida. Gerada pelo KiCad com DRC, conferência pino a pino, só B.Cu e largura mínima de 3 mm nos caminhos de corrente; 7 testes negativos; PDF 1:1 para transferência e furação.
- Chassi v4: a placa entra no lugar da placa de fusível de 30 × 30 (espaçadores de 10 mm, 2 furos e um passa-fio novo no andar 2); fios novos (`chave_placa`, `alim_xl1`, `alim_xl2`; sai o jumper de um borne para o outro).
- O botão de largada no painel foi desfeito: a equipe já tem um botão no J14 (placa da ESP32 sem mudança). A placa de interface volta a 16 × 7 furos.
### Alterado (27/11/2026, rodada 2c: painel do operador)
- Placa de interface vira o painel do operador (17 × 7 furos, 43 × 18 mm; D-035): botão de LARGADA (S3) no lugar do jumper J14, ligado por 2 fios Dupont, ao lado do botão de DESLIGAR e dos LEDs. 11 testes negativos no desenho (novo: botão de largada ligado ao GND da Jetson).
- Chassi v4: botão de largada, J3 e cabo `largada_j14` no modelo; o acesso ao botão de largada passa para o painel.
- Luz: instruções para a fita COB 5 V comprada (não usar o controle de toque, que regula por PWM e faz faixas na imagem; 3 pedaços de 5 cm; medir a corrente).
### Alterado (27/11/2026, rodada 2b: placa de interface)
- `hardware/placa_desligar/layout.py` (`make placa-interface`): placa de interface 16 × 7 furos desenhada furo a furo (lado dos componentes e da solda em `imagens/placa_perfurada.png`), com verificação de redes, furos, corpos, parafusos, pontes e bordas e 10 testes negativos. Grava `layout.json`, que o chassi v4 lê (D-034).
- O MOSFET da luz sai da placa e vai para um módulo junto da luz (J2 de 3 vias: 5V, LUZ, GND). Chicote do J41 com 8 fios (15–20, 2 e 6).
- Chassi v4: passa-fios dos motores no andar 3 para a frente da placa da ESP32 (o do motor direito ficava embaixo da placa de interface). Nova verificação "cabo não atravessa placa de circuito" (e teste negativo), que corrigiu também as rotas do VM esquerdo, do VBAT e do chicote do J41. Fios do VM: ≥ 216 / 156 mm.
### Adicionado (27/11/2026, rodada 2)
- Luz da câmera e LED amarelo "código rodando" na placa extra, que vira placa de interface (D-033): `jetson/robocar/leds.py`. A luz (J41 pino 15, IRLZ44N, 5 V regulados) acende antes de abrir a câmera no `seguir_linha.py` e no `calibrar.py`, apaga ao sair e com 5 quadros seguidos sem imagem; o amarelo (pino 19) pisca 1 Hz esperando e 4 Hz andando. `seguir_linha.py --sem-leds`. O serviço `botao-desligar` exporta os 2 pinos e libera a escrita para o programa do robô (`Before=robocar.service`). 7 testes novos (6 em `test_leds.py`, 1 no serviço).
- Chassi v4: placa extra de 30 × 18 para 40 × 18 mm, LED amarelo no modelo e chicote do J41 com 7 fios (pinos 15–20 + pino 2). 51 verificações e 30 testes negativos passam; DXF, PDF, STEP e imagens regerados.
### Adicionado (27/11/2026, rodada 1)
- `make metricas` (`jetson/metricas_log.py`, `robocar/metricas.py`): números da corrida a partir do log CSV (tempo andando, distância e velocidade pelos encoders, vezes que perdeu a linha, % de quadros com linha, |erro| p50/p95, cruzamentos, fps real, maior travada, processamento, queda da bateria). 4 testes.
- `docs/08_diario.md`: diário de engenharia das rodadas de otimização.
### Adicionado (26/11/2026, chassi v4)
- `mecanica/chassi_v4/`: chassi de **3 andares** (D-031), 162 × 143 × 160 mm (o v3 tinha 240): XL4016 e bateria no piso (bateria atravessada, sai pela direita), Jetson de través no 2º andar com as portas para trás, placa da ESP32, placa de desligar e mastro curto da câmera no 3º. Bitola 124 mm. Andares 2 e 3 removíveis com porcas presas.
- Curva limitada a 0,65 g (R100 a ≤ 0,80 m/s; D-032): o carro tomba com 0,77 g. A verificação de CG passa a comparar o tombamento com esse limite.
- 51 verificações e 30 testes negativos (novos: bateria saindo pela roda, ar em cima do dissipador, pilar sobre a porca, limite de curva); auditoria do DXF em todas as chapas. `make chassi*` passa a usar o v4; o v3 fica como referência.
### Adicionado (25/11/2026, chassi v3)
- `mecanica/chassi_v3/`: chassi definitivo em MDF 3 mm (D-026): Jetson baixa sobre a bateria (túnel com pino de trava, sai pela frente), caixa traseira com os 2 XL4016 e tampo removível com a placa da ESP32 sobre o eixo, quilha central, pisos sobrepostos que nivelam a esfera de 15 mm. 240 × 140 × 154 mm, 633 g, CG a 36 mm; 1 chapa de 390 × 270 mm.
- Gerador `fonte/gerar.py` (`make chassi`): STEP montado, DXF, pente de teste com gabaritos de furação da Jetson, do XL4016 e da placa da ESP32, PDF 1:1 em A3 com régua, imagens, `verificacao.md` (cabos com comprimento de corte, massas, fixadores) e `resumo.json`.
- 52 verificações automáticas que param o `make` (regulamento, interferência com volumes de acesso, câmera em toda a faixa de ângulo e o que ela vê do carro, material mínimo/entalhe/peça solta/gravação, CG e tombamento, cabos, e a releitura do DXF gravado) e 28 testes negativos (`make chassi-negativos`); `make chassi-cortar` barra o corte com medida estimada.
- `fonte/analise.py`: 3 arquiteturas e 4 rodas no mesmo modelo de volta; rodas de 42 mm mantidas (D-027).
- Botão de desligar a Jetson no J41 com LED "pode desligar a chave" (D-028): `hardware/placa_desligar/`, `jetson/robocar/botao_desligar.py`, `jetson/servico/botao_desligar.py` e `botao-desligar.service` (instalado por `make servico`); 8 testes.
- `docs/06_testes.md`: T15 (desligar), T16 (temperatura), T17 (massa e CG), T18 (chassi v3).
### Alterado (25/11/2026)
- Controle: `acel_max` = 2,0/s limita só a subida da velocidade (o chassi v3 empina acima de ~0,47 g; D-030). 2 testes novos; a simulação do firmware confere o PWM depois da rampa (26/26).
### Adicionado (25/11/2026)
- `make calibrar-auto` (`calibrar.py --auto`): calibração sem janela pelo SSH (o `ssh -X` derrubava a câmera). Otsu em 30 quadros depois de a exposição estabilizar; salva e grava uma foto (imagem + máscara) em `dados/capturas/`.
- `make diagnostico` (`jetson/servico/diagnostico.sh`): junta serviço, kernel, reinícios, configuração, logs CSV e fotos num `.tar.gz`.
### Corrigido (25/11/2026)
- Calibração automática (tecla A e `--auto`): com só o chão na imagem, o Otsu dividia o ruído em "branco" e "preto" (ex.: 204/195) e salvava uma calibração inútil; agora exige 25 de separação. 3 testes novos.
### Alterado (25/11/2026, a partir dos logs do teste no chão de 22/11)
- **Visão:** a razão do limiar vinda da calibração fica entre `razao_min` 0,35 e `razao_max` 0,70. A calibração de 22/11 (branco 106, preto 66) dava razão 0,81: o chão virava "escuro", e 46 % dos quadros acusavam cruzamento falso e a linha sumia. O limiar também é suavizado entre quadros (`suavizar_limiar` 0,3); no log ele pulava de 57 a 187. `calibrar.py` avisa contraste baixo abaixo de 60 (era 40). 5 testes novos, um deles reproduzindo o caso real.
- **Controle:** `v_busca` 0,25 → 0,45 e `tempo_busca_s` 0,6 → 1,0. Com 0,25 o carro não girava no chão e parava por "linha perdida".
- **Protocolo v2 / botão:** segurar o botão de largada 3 s com o robô parado liga a flag DESLIGAR na telemetria e a Jetson faz `shutdown` (regra do sudo instalada pelo `make servico`). A largada passa a ser ao **soltar** o botão; apertar com o robô armado continua parando na hora. LED pisca muito rápido ao desligar. Firmware e Jetson precisam ser atualizados juntos. Simulação do firmware: 26/26 (6 novas).
### Corrigido (24/11/2026, revisão do código)
- `abrir_porta`: espera a ESP32 reiniciar (1,5 s) depois de cada reabertura; antes a conferência podia falhar com o link bom e a última tentativa voltava sem limpar o buffer.
- `teste_movimento.py`: não fica preso para sempre se a ESP32 não aceitar comandos (SEM_JETSON) ou parar de mandar telemetria; com `--armar`, repete o `$A` a cada 0,5 s; recusa velocidades fora de 0–1 e tempos negativos. 4 testes novos.
- Docs: o botão de largada é o GPIO4 (J14), não o GPIO23.
### Adicionado (24/11/2026)
- `jetson/servico/` e `make servico`: início automático no boot (systemd). Abre o modo corrida e espera o botão de largada; espera a ESP32 aparecer, reinicia se o programa cair e para com SIGINT (desarma a ESP32). Unidade conferida com `systemd-analyze verify`; falta testar na Jetson.
### Corrigido (22/11/2026)
- `robocar/esp32.py`: `abrir_porta` confere se chega telemetria legível; se vier embaralhada (primeira abertura depois de ligar o USB, Jetson Nano + CP2102), reabre a porta em 9600 e volta para 115200, até 3 vezes. 4 testes novos.
- Porta serial aberta em modo exclusivo: um segundo programa na mesma porta (ex.: `make movimento` rodando duas vezes) dá erro em vez de misturar comandos e telemetria.
### Adicionado (22/11/2026)
- `jetson/teste_movimento.py` e `robocar/manobra.py` (`make movimento`): o mesmo teste (frente, giro de 360° e ré) comandado pela Jetson com o firmware do robô; largada pelo botão, botão de novo para na hora; mostra os pulsos dos encoders de cada etapa. Giro padrão 0,6 por 2,0 s (medido no chão). 5 testes novos (`test_manobra.py`, com uma ESP32 falsa) e conferido com o firmware simulado.
### Adicionado (21/11/2026)
- Sentido dos motores (T05 no carro): as duas rodas giravam ao contrário; `INVERTER_E = true` e `INVERTER_D = false` no `config.h` e no teste de movimento (roteiro da simulação ajustado, 20/20 OK). Giro do teste a 60 % por 1,2 s.
- `firmware/teste_movimento/`: teste sem a Jetson. No botão de largada, anda para a frente, gira 360° no lugar e anda de ré; botão de novo para na hora; mostra os pulsos dos encoders de cada etapa. Conferido numa simulação no PC (Arduino falso); falta testar no carro.
- Primeiros testes reais: firmware compilado (core 3.3.12) e gravado na ESP32; câmera a 60 fps (3,8 ms por quadro) e Jetson ↔ ESP32 funcionando (`make bancada`); Jetson na bateria pelo plug P4 (pelos pinos 5 V com fio jumper ela desligava no boot).
### Corrigido (placa v0.8, ajustes da equipe, 19/11/2026)
- `hardware/placa_esp32/`: incorporados os ajustes feitos no KiCad 10 (placa **80 × 73**, motor em Y, R2–R4 no meio da ESP32, J2 alinhado com o C1, texto BLITZ). Corrigido o GND dos drivers, que ia ao plano por um toco e passava por um trecho de 0,4 mm: voltou a ser trilha de 1,5 mm (D-025). Plano de volta para 0,6/1,0/1,0 mm. Borda exata, furos simétricos, degraus e curva de 90° tirados. DRC 0, paridade OK.
- Esquemático: PWR_FLAG em VM_E, VM_D e GND (3 erros do ERC) e tudo na grade de 1,27 mm (98 avisos). Ligações iguais.
- Novo `ferramentas/netlist_texto.py`: lê o esquemático do KiCad 10 sem o KiCad (usado pelo gerador e pelo `verificar.py` quando o kicad-cli é mais velho). `.history/` (VS Code) no `.gitignore`.
### Alterado (placa v0.8, 19/11/2026)
- `hardware/placa_esp32/`: **placa espelhada** (D-024), 80 × 70 mm: tudo do motor esquerdo à esquerda e do direito à direita, ESP32 no meio com o USB para trás e área sem cobre embaixo da antena. Ilhas retangulares arredondadas alongadas (furo e passo iguais), trilhas de 1,0 mm (sinal) e 1,5 mm (potência), curvas chanfradas a 45°, saída reta das ilhas, 62 gotas, plano de GND em volta de tudo. 3 jumpers (JP3 novo), resistores de passo 7,62 mm (R2–R4 embaixo da ESP32), encoders na ordem A, B, −, +. DRC 0, paridade OK.
- Esquemático: pinagem nova da ESP32 e JP3 (`SLEEP_D_JP`); `config.h` com os GPIOs novos; `docs/03_hardware.md` (pinagem) atualizado.
- Novo gerador `ferramentas/montar_placa_v08.py`; `verificar.py` mede a distância aos furos pela ilha inteira; regras novas no `.kicad_dru`.
- Novo `LISTA_DE_SOLDAGEM.md` (o que é cada peça e se já temos); BOM e `jumpers.json` refeitos; PDFs, furação, STEP e imagens refeitos.
- Pendente: chassi ainda com a placa v0.7.
### Alterado (placa v0.7, 18/11/2026)
- `hardware/placa_esp32/`: **USB da ESP32 para a frente do carro** (D-023): layout da v0.6 girado 90°, placa de **63 × 72,5 mm**; serigrafia refeita, BOM/jumpers com coordenadas novas. DRC 0, paridade OK, zona salva conferida.
- `verificar.py`: acusa zona de GND desatualizada no arquivo salvo.
- `mecanica/chassi/`: placa com a frente em x = 124 mm, furos novos no andar 1, paredes sem a janela de USB; DXF/PDF, STEP e imagens refeitos.
### Alterado (placa v0.6, 18/11/2026)
- `hardware/placa_esp32/`: roteamento refeito (D-022): **72,5 × 63 mm** (era 80 × 67), **furos M3 nos 4 cantos**, GND da ESP32 (pinos 14 e 29) ligado ao plano por **alívio térmico com 2 raios** em vez dos tocos de trilha. Esquemático e pinagem iguais. DRC 0, paridade OK, só 0/45/90°, cobre não-GND a ≥ 3,6 mm dos furos.
- `verificar.py` confere também ângulos, larguras e a distância do cobre aos furos; BOM e `jumpers.json` com as coordenadas novas.
- `mecanica/chassi/`: `chassi.py` com o tamanho e os furos novos da placa; `corte_MDF.dxf`/PDF, `chassi_montado.step` e imagens refeitos.
### Corrigido (placa v0.5.1, 18/11/2026)
- `hardware/placa_esp32/`: projeto KiCad só com cobre em **B.Cu** (D-021): os 2 jumpers deixaram de ser trilhas em F.Cu + 4 vias e viraram componentes JP1/JP2 (esquemático e placa, redes `ME_IN2_JP`/`MD_IN2_JP`); `placa_esp32.kicad_dru` faz o DRC acusar qualquer trilha/zona em F.Cu ou via. Cobre e furação iguais aos da v0.5.
- Pegadas ligadas aos símbolos (o "Atualizar PCB a partir do esquemático" não recria peças); furos de fixação marcados "só na placa"; símbolos da biblioteca apontando para as pegadas `_SoldaManual`.
- 3D: ESP32 com o STEP de 30 pinos baixado pela equipe; DRV8833 só com as barras fêmea nativas; apagados os `.wrl` desenhados à mão. `placa_esp32.step` e `imagens/vista_3d.png` refeitos.
- Serigrafia M−/M+ e JP1/JP2 afastada das ilhas. DRC: 0 violações; paridade esquema × placa: 19 peças, 23 redes.
- Avisos do DRC do KiCad 10: 17 ilhas sem a rede `unconnected-(…)` e 5 pegadas `Fio_0.75mm2_*` fora da lista de materiais (corrigidos; `verificar.py` agora confere os dois).
- Novos `gerar_saidas.sh` (`make placa`) e `verificar.py` (`make drc`). README da placa com a conferência da revisão feita por outra IA.
### Alterado (placa v0.5, 18/11/2026)
- `hardware/placa_esp32/`: placa refeita **enxuta, para ficar embaixo da Jetson** (D-017): 80 × 67 mm, face simples, trilha ≥ 1 mm, **2 jumpers** (eram 11). Na placa ficam só a ESP32, os 2 DRV8833 com 470 µF, os pontos de solda dos fios, o divisor da bateria e os pull-downs do nSLEEP; fusível, chave e XT60 vão para o chicote. Esquemático novo gerado da mesma tabela de ligações da placa; DRC sem erros de cobre; paridade esquema × placa OK.
- Encoders em 3,3 V direto na ESP32, sem CD4050B e 78L05 (D-018, substitui D-011).
- Motores em 7,2 V (D-019); `docs/03_hardware.md` (energia, cálculos, velocidade, pinagem) e `docs/06_testes.md` (T03, T06, T09) atualizados.
- `config.h`: pinagem nova (motores 16/17 e 19/21, nSLEEP 4 e 18, encoders 32/33 e 25/26); `PIN_BUZZER = -1`. Firmware: um nSLEEP por driver (D-020), buzzer opcional, encoder direito com INPUT_PULLUP. Checagem de sintaxe OK.
### Alterado (placa v0.4, 17/11/2026)
- `hardware/placa_esp32/`: placa refeita para corrosão manual (D-015): face simples, trilha mínima de 1 mm, folga 0,5 mm, ilhas grandes (`lib/robocar_sm.pretty`), 103 × 95 mm e 11 jumpers. J2 dividido em J2 (entrada do XL4016 #2) e J4 (saída de 6 V). DRC sem erros de cobre; paridade esquema × placa OK; ERC a rodar no KiCad 10.
- `config.h`: encoder esquerdo com A no GPIO33 e B no GPIO32 (D-016); `docs/03_hardware.md` atualizado.
### Adicionado
- `hardware/placa_esp32/`: esquemático KiCad 10 da placa da ESP32, numa folha só com blocos ligados por fios, e **placa (PCB) de face simples** de 130 × 105 mm com plano de GND e 15 jumpers (D-014). ERC 0 violações; DRC 0 violações, 0 ligações faltando, paridade com o esquemático OK.
- `hardware/placa_esp32/fabricacao/`: arte do cobre 1:1 para transferência térmica, folha de montagem com jumpers, furação e mapa de brocas.
- Ponte espelhada nos DRV8833 (D-013), canais do CD4050B escolhidos pela posição na placa e TO-92 de pernas largas.
- Encoders em 5 V (78L05) com conversão para 3,3 V por CD4050B; pull-down no nSLEEP dos drivers; buzzer por transistor (D-011).
- `hardware/placa_esp32/lib/`: símbolo, footprint e 3D simplificado da ESP32 DevKit V1 (30 pinos) e do módulo DRV8833, a partir de medidas com fonte (D-012).
### Alterado
- `docs/03_hardware.md`: ESP32 identificada como DevKit V1 de 30 pinos; encoders via CD4050B.
- `docs/06_testes.md`: teste T06 refeito para a placa com CD4050B.
- `config.h`: só comentários (encoders e ponte espelhada); nenhum pino mudou.

## [0.2.0] — 2026-11-09
### Reestruturado
- Código da Jetson virou a biblioteca `jetson/robocar/` + programas finos (`seguir_linha.py`, `calibrar.py`; `peb.py` renomeado para `calibrar.py`).
- Parâmetros com fonte única (`PADRAO`) e validação de chaves; `config/` separado do código; calibração fora do git.
- Testes migrados para `unittest` (35 testes), com link serial testado contra uma porta falsa.
- `Makefile` como ponto de entrada; documentação dividida em `docs/01…07` + `docs/decisoes.md`; `CONTRIBUTING.md`.
- Firmware movido para `firmware/`, com pinos em `config.h`.
### Alterado
- Firmware: máquina de estados (SEM_JETSON/PRONTO/ARMADO/FALHA_BATERIA); arma só com a Jetson ativa; watchdog em dois níveis (freia em 250 ms, desarma em 1 s); botão de largada no GPIO23; pinagem alinhada à planilha da equipe (GPIO13 em vez de 14).
- Protocolo v1: telemetria com `estado` e `flags`; comando `V` (versão) com checagem na Jetson.
- `--armar` aguarda a ESP32 ficar PRONTO.
- Compras: fonte 5 V removida (há fonte de bancada no laboratório); cabinho 0,75 mm² acrescentado; plug P4 ×3; frete Smart Kits simulado para o CEP; câmera IMX219-160 e Jetson 4 GB registradas.

## [0.1.0] — 2026-11-09
### Adicionado
- Pipeline de câmera de baixa latência, detecção por faixas, limiar adaptativo, controle PD com antecipação, parada por linha perdida e por marca.
- Calibração salva em arquivo, protocolo serial com checksum, primeira versão do firmware.
- Planilha de compras com 3 cotações, fretes e orçamento.

## [0.0.1] — anterior a 2026-11-09
- `peb.py` e `seguir_linha.py` originais (preservados em `legado/`).
