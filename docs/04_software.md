# 04 — Software

## 1. Organização do código da Jetson

```
jetson/
├── seguir_linha.py      programa principal (visão + controle + ESP32 + log)
├── calibrar.py          calibração preto/branco → config/calibracao.json
├── config/              config.json (ajustes da equipe), calibracao.json (gerado; fora do git)
├── robocar/             biblioteca: toda a lógica, sem dependência dos programas
│   ├── configuracao.py  PADRAO (fonte única dos parâmetros) + leitura/validação
│   ├── camera.py        captura CSI (GStreamer) / webcam / vídeo
│   ├── visao.py         detecção da linha (lógica pura)
│   ├── controle.py      lei de controle e estados (lógica pura)
│   ├── protocolo.py     mensagens Jetson ↔ ESP32 (lógica pura)
│   ├── esp32.py         porta serial (usa protocolo)
│   ├── desenho.py       sobreposições de depuração
│   ├── experimento.py   testes controlados: sorteio, retomada e registro das corridas (D-108)
│   └── registro.py      log CSV e gravação de vídeo em dados/
└── testes/              unittest + gerador de imagens sintéticas + benchmark
```

**Regras de dependência:**
* programas → `robocar`;
* `esp32` → `protocolo`;
* `desenho` → `visao`;
* nada em `robocar` importa um programa;
* `visao`, `controle` e `protocolo` não fazem E/S, por isso são testáveis sem hardware.

**Compatibilidade:** Python 3.6 e NumPy 1.13 (JetPack 4.6). Não usar `dataclasses`, `np.quantile` nem sintaxe 3.8+. A conferência foi feita com `vermin`.

## 2. Captura (camera.py)

* Modo padrão 1280 × 720 @ 60 fps, reduzido **no hardware** (nvvidconv) para 320 × 180 em **GRAY8**. Não há conversão de cor na CPU.
* `appsink drop=true max-buffers=1 sync=false`: sempre o quadro mais recente. No original a fila era ilimitada, o que fazia a latência crescer ([decisoes.md](decisoes.md) D-004).
* Fallbacks automáticos: GRAY8 → BGR; exposição manual → automática, se o L4T recusar.
* `--fonte` aceita índice de webcam ou arquivo de vídeo, para desenvolver no PC.
* IMX219-160: o campo de visão largo traz distorção nas bordas. Por ora o erro é medido em pixels, sem corrigir a lente. Se o erro perto das bordas atrapalhar o controle, corrigir com a calibração da câmera [T].

## 3. Visão (visao.py)

1. ROI = parte inferior da imagem (`inicio_roi`). Limiar → máscara de pixels escuros. Abertura 3 × 3 remove ruído. Padrão desde 28/11: limiar **local** (cada pixel comparado com a mediana do chão ao redor, D-042).
2. **Limiar adaptativo:** `limiar = razao × percentil90(ROI)`. A `razao` vem da calibração (limiar/branco). Acompanha a iluminação do local e a exposição automática ([decisoes.md](decisoes.md) D-003).
3. A ROI é dividida em `n_faixas` faixas, de baixo para cima. Em cada faixa: perfil de colunas escuras → segmentos contínuos.
4. O segmento escolhido é o **mais próximo da posição prevista**, extrapolada das faixas de baixo ou do quadro anterior. Assim:
   * em cruzamentos e interseções em X o robô continua na linha que seguia;
   * segmento **largo demais** (linha perpendicular ou marca) não é usado → `cruzamento`;
   * entre dois quadros a linha anda poucos px: numa faixa, trecho a mais de `salto_quadro_frac` × largura (competição 0,12) de onde ela estava no quadro anterior (limite × quadros sem vê-la) é outro trecho da pista ([D-081](decisoes.md));
   * pista sem cruzamentos (`curva_deitada`, competição true): trecho largo que sai da linha para **um lado só** e não é maciço é a linha inclinada no ápice da curva e vale como linha, pelo centro dele ([D-079](decisoes.md));
     Sem linha fina embaixo (linha atravessada na diagonal em todas as faixas, `curva_deitada_sem_base`) também vale; acima de uma faixa deitada só vale outro trecho largo que continua o de baixo. O box se mede pela linha fina ([D-082](decisoes.md)).
   * segmento **longe demais** da previsão (outra linha, ruído) não é usado.
   * **entrada do box** (`box`): a linha termina numa borda perpendicular que sai para os dois lados, perto (faixa 0 ou 1), sem nada continuando acima ([D-047](decisoes.md));
   * **X em ângulo** ([D-054](decisoes.md)): trecho entre 1,5 e 2,5 × a largura da linha é linha + braço juntos; a linha fica na parte mais perto da previsão. A previsão de cada faixa é a posição dela no quadro anterior;
   * **câmera torta:** com `config/alinhamento.json` (`make alinhar`), o erro é medido a partir de onde a linha aparece com o robô centrado e reto;
   * **trecho contínuo** ([D-059](decisoes.md)): se a linha escolhida "pula" de lado mais que `passo_max_faixas` × a altura da faixa entre faixas vizinhas, fica o maior trecho contínuo (um pedaço de fita atravessada numa faixa só não manda mais na direção);
   * segmento **fino demais** (espessura média < `largura_min_rel` × largura típica da linha: rejunte, veio, risco) nem é candidato ([D-045](decisoes.md)).
5. Saídas:
   * `erro` (faixa mais próxima, −1 = esquerda … +1 = direita);
   * `erro_longe` (faixa válida mais distante);
   * `inclinacao`;
   * `cruzamento`, `varias_linhas`;
   * `marca` (fração escura ≥ `marca_frac_escura`).

## 4. Controle (controle.py)

* `u = kp·erro + kd·d(erro)/dt + k_frente·erro_longe`, limitado a [−1, 1]. A derivada passa por um filtro passa-baixa.
  Com a linha de perto perto da borda (|erro| > `frente_corta_de`, competição 0,35) e a de longe do **outro** lado (o outro braço de um U), o peso de longe cai até 0 em `frente_corta_ate` (0,6): a câmera não perde a linha ([D-084](decisoes.md)).
* Velocidade: `v = v_max − (v_max − v_min) · min(1, max(|erro|, |erro_longe|) / severidade_max)`. O robô freia **antes** da curva.
* Rodas: `esquerda = v + u`, `direita = v − u` (`|u|` ≤ `giro_max`), normalizadas para que nenhuma passe de 1. A roda de dentro nunca fica abaixo de `roda_dentro_min` (nem ré, nem 0 = freio na ESP32): o que faltar vai para a roda de fora, mantendo a diferença 2u ([D-046](decisoes.md)).
* Subida de `v` limitada a `acel_max` (fração do PWM por segundo, padrão 2,0 ≈ 0,4 g): o chassi v3 levanta a esfera acima de ~0,47 g ([D-030](decisoes.md)). Só a subida: frear e virar continuam imediatos. Na largada, 0 → 0,35 leva 0,18 s.
* Linha sumiu **indo reto** (último `|erro|` e `|erro_longe|` ≤ `reto_max_erro`) ou num **cruzamento** (com os dois ≤ `reto_max_erro_cruzamento`; acima disso era curva, D-046): estado AVANCANDO, segue reto a no máximo `v_avanco` por até `avanco_s`. Se a linha volta, segue normalmente (cruzamento, falha na fita); se não volta, PARADO "fim da linha" — é assim que o robô entra no box e para ([D-038](decisoes.md)).
* **Box** ([D-047](decisoes.md)): entrada vista em `box_quadros` quadros seguidos → segue reto sem olhar a linha e para depois de `box_cm` pelo encoder (`Odometro`, `pulsos_por_cm`). O "fim da linha" também para pela distância (`avanco_cm`); sem encoder, pelo tempo (`avanco_s`).
* **Box falso** ([D-049](decisoes.md)): depois de entrar no box, se a linha aparece no centro (`box_cancelar_*`), cancela e volta a seguir.
* **Voltar a seguir sem cortar caminho** ([D-053](decisoes.md)): girando para um lado, só vale linha desse lado ou perto do centro; depois de seguir reto, só linha à frente (`readquirir_centro`). Dentro do box, corrige para o meio entre as laterais (`box_centro`, `box_kp`).
* **Destravar** ([D-048](decisoes.md)): rodas comandadas e encoder parado por `destravar_apos_s` → soma força aos poucos (`destravar_taxa`, até `destravar_max`) até o robô se mexer; desiste depois de `destravar_desiste_s` sem resposta.
* Linha sumiu **numa curva**: BUSCANDO, gira para o último lado visto por até `tempo_busca_s`; depois PARADO. Com `busca_lado_longe`, se a linha some atravessada (de perto até `busca_lado_longe_perto` do meio, de longe do outro lado e mais longe), o lado é o da de longe ([D-098](decisoes.md)).
* Com a linha perdida (BUSCANDO ou AVANCANDO), uma detecção só conta depois de aparecer em ≥ `readquirir_faixas` faixas por ≥ `readquirir_quadros` quadros seguidos: um pedaço de sombra ou do canto da imagem numa faixa só não faz o robô virar atrás dele ([D-045](decisoes.md)). Girando (BUSCANDO), a linha do lado do giro **parada** numa faixa só por `readquirir_uma_faixa_quadros` quadros (competição 12, variação ≤ `readquirir_uma_faixa_var`) também vale: é o giro travado com a linha à vista ([D-084](decisoes.md)).
* **Box preto preenchido** (pista de linha preta, `visao.box_escuro_rel`): medido numa máscara de preto absoluto, porque o limiar local só vê a borda dele; ponto de linha junto da mancha é a borda do box ([D-085](decisoes.md)).
* **Trava num degrau** (`controle.destravar_tranco_s`): mandando virar, com a força extra no máximo e a imagem parada, o destravar não desiste e dá trancos curtos com as duas rodas a 1,0 ([D-085](decisoes.md)).
* **Jetson lenta** (`controle.quadro_ref_s`): com o intervalo médio entre quadros acima de 0,0185 s (menos de ~54 fps), a correção e a velocidade acima de `v_min` encolhem na proporção (até ×0,5); a tela mostra "LENTA ×…" e o terminal avisa a cada 5 s. O `make diagnostico` grava os processos que mais usam CPU ([D-088](decisoes.md)).
* **Freio da roda de fora na saída da reta** (`controle.fora_saida_reta_s` 0,5): até 0,5 s depois da última reta confirmada, virando forte (roda de dentro freada), a roda de fora fica em no máximo `fora_saida_reta_max` 0,45, para o robô perder o embalo antes da curva fechada ([D-091](decisoes.md)). Com `fora_saida_cm_s` (desligado), vale também depois de andar quase reto acima dessa velocidade pelo encoder ([D-092](decisoes.md)).
* **Antecipação da curva** (`visao.antecipa_de`, `controle.antecipa_peso`, desligados): a linha é seguida acima da área analisada; se lá em cima ela já está fora do meio, a severidade sobe e o robô freia antes de a curva chegar. Só a velocidade muda, o rumo continua o da área analisada ([D-093](decisoes.md)).
* **Olhar mais alto quanto mais rápido** (`controle.antecipa_v_de`, `antecipa_v_ate`, `antecipa_v_peso`, `antecipa_v_zona`, desligados; usa as sub-faixas de `visao.antecipa_*`): com a velocidade comum acima de `antecipa_v_de`, o maior desvio da linha nas sub-faixas acima da área analisada entra na severidade; quanto mais rápido, mais sub-faixas (mais alto na imagem), todas a partir de `antecipa_v_ate`. Só freia. Com `antecipa_v_zona` [de, ate], só nesse trecho (cm do encoder). Coluna `antecipa_v` no log ([D-099](decisoes.md)).
* **Duas tomadas** (`make competicao`, D-094/[D-096](decisoes.md)): a 1ª largada roda este código com `--uma-largada` (o programa termina quando ela acaba) e a tomada 2 roda o código exato de 88ccb3e numa cópia em `~/Robocar-segura`. `--tomada1` (troca de config na 2ª largada no mesmo programa) e `controle.re_so_direita` continuam disponíveis. **Zonas rápidas** (`controle.zonas_rapidas`, D-097/[D-101](decisoes.md)): por distância do encoder, `v_min` e `severidade_max` maiores e, opcionais, `v_max` e teto da roda de fora da zona. **Zona lenta** (`controle.zona_lenta_*`): velocidade máxima num trecho por distância do encoder (pista conhecida); com `zona_lenta_fora_max`, também o teto da roda de fora nesse trecho, para subir `roda_fora_max` no resto da volta sem mudar o U ([D-100](decisoes.md)). **Outros trechos lentos** (`controle.zonas_lentas`, [D-103](decisoes.md)): `[[de, ate, v], ...]`, cada um como a zona lenta (o grampo depois da reta). **Saídas de curva para reta** (`controle.saidas_reta`, [D-102](decisoes.md)): nesses trechos a severidade segura cai `saida_sev_decai` por s e a reta confirma em `saida_reta_confirma_s`, para acelerar antes. **Busca pela memória** (`controle.buscas_memoria`, [D-104](decisoes.md)): onde a linha sempre some, para o lado de sempre, a busca gira na velocidade da virada desde o início. **Âncora** (`controle.ancora_busca`, [D-105](decisoes.md)): na 1ª busca na janela do U, a distância passa a valer a posição medida (coluna `dist_pista` no log).
* A ESP32 recebe esquerda e direita trocadas quando `esp32.trocar_motores` = true (motores nos conectores trocados; conferir com `make movimento OPCOES="--armar --lados"`, [D-045](decisoes.md)).
* Ao parar (PARADO), a Jetson ainda manda motores em zero por `parada.freio_s` (a ESP32 armada com zero = freio) e só então desarma; desarmada, a roda fica solta.
* Marca do box (opcional): parada após `tempo_minimo_s` e `frames_confirmacao` quadros seguidos.
* Os ganhos atuais (`kp` 0,6, `kd` 0,05, `k_frente` 0,3, `v_max` 0,35) são **iniciais e conservadores**. O ajuste é feito na pista com os logs.

## 5. Parâmetros

* **Valores padrão e explicação de cada parâmetro:** `PADRAO` em [configuracao.py](../jetson/robocar/configuracao.py). É a fonte única.
* **Ajustes da equipe:** [config/config.json](../jetson/config/config.json). Só o que difere ou o que se ajusta com frequência.
* **Validação:** chave desconhecida = erro (pega erro de digitação). Chaves iniciadas por `_` são comentários.
* **Ver os valores efetivos:** `make config`.

| Para ajustar… | Parâmetros |
|---|---|
| Orientação, modo e exposição da câmera | `camera.flip_method`, `captura_*`, `fps`, `exposicao_ns`, `ganho`, `trava_auto_exposicao`, `trava_balanco_branco` |
| Região analisada e robustez | `visao.inicio_roi`, `n_faixas`, `limiar_modo`, `salto_max_frac`, `fator_largo` |
| Limiar com calibração ruim ou luz variando | `visao.razao_min`, `razao_max`, `suavizar_limiar` |
| Bifurcação e box | `visao.preferencia_bifurcacao`, `visao.marca_frac_escura`, `parada.*` |
| Comportamento na pista | `controle.kp`, `kd`, `k_frente`, `v_max`, `v_min`, `severidade_max`, `acel_max`, `giro_max`, `roda_dentro_min` |
| Limiar local (padrão): cantos e sombras não viram linha | `visao.limiar_modo`, `fundo_px`, `fundo_min`, `razao_local_max` ([D-042](decisoes.md)) |
| Perda de linha, fim da linha e box | `controle.box_cm`, `avanco_cm`, `pulsos_por_cm`, `box_quadros`, `box_tempo_minimo_s`, `visao.box_faixa_max`, `box_lados_rel`, `controle.reto_max_erro`, `reto_max_erro_cruzamento`, `avanco_s`, `v_avanco`, `tempo_busca_s`, `v_busca`, `readquirir_faixas`, `readquirir_quadros`, `parada.freio_s` |
| Piso com juntas, veios e riscos | `visao.largura_min_rel`, `abertura_px` ([D-045](decisoes.md)) |
| Motores nos conectores trocados | `esp32.trocar_motores` ([D-045](decisoes.md)) |
| Testes controlados: imitar a Jetson lenta | `experimento.cadencia_hz` ([D-108](decisoes.md); 0 = desligado) |

## 6. Dados de teste

* `--gravar` salva os quadros crus. `--fonte <vídeo>` reprocessa com outros parâmetros, permitindo ajustar a visão **sem a pista**.
* `--log` salva um CSV por quadro (colunas em [registro.py](../jetson/robocar/registro.py)). O arquivo recebe flush a cada 0,5 s e fsync (numa thread, sem travar o controle) a cada 2 s: um corte da chave perde só os últimos ~2 s, não a corrida inteira.
* `make teste TESTE=<nome>`: corridas com a condição sorteada, sem cabo ([11_testes_controlados.md](11_testes_controlados.md)).
* `--fotos [SEG]` (ou `make fotos`), para trabalhar **só pelo SSH**: salva imagem + máscara lado a lado a cada SEG s e nos eventos (largada, linha sumiu, parou) em `dados/capturas/<data>/`, até 400 fotos. Traga para o PC com `scp`.
* A tecla `f` salva o quadro atual (com janela).
* Tudo vai para [dados/](../dados/), que fica fora do git.

## 7. Código original e o que mudou

Os originais estão intactos em [legado/](../legado/).

**`peb.py` → `calibrar.py`:**
* a lógica (mediana de uma região, limiar = média) estava correta e foi mantida;
* o limiar não era salvo: era preciso copiar `LIMIAR = 60.5` à mão. Agora é salvo em JSON;
* calibrava no centro da imagem, e não na região usada pelo seguidor. Agora a região inferior é o padrão;
* faltava conferir contraste e branco > preto. Foram adicionados a calibração automática (Otsu) e a pré-visualização da máscara.

**`seguir_linha.py`:**

| Problema no original | Efeito | Correção |
|---|---|---|
| Fila do appsink ilimitada | Latência crescente | Fila de 1 quadro |
| 1920 × 1080 → BGRx → videoconvert (CPU) → BGR → cinza; blur, abertura, fechamento e contornos em 960 × 243; `imshow` e `print` a cada quadro | CPU gasta à toa | 320 × 180 GRAY8 no hardware; janela a cada N quadros; `print` a 2 Hz; modo sem janela |
| Limiar fixo 60,5 | Falha com pouca luz e com exposição alta (testes) | Limiar adaptativo calibrado |
| Maior contorno + centroide | Erro de −0,203 numa interseção em X (ideal 0) | Faixas com previsão: erro 0,000 |
| Só erro lateral | Reage tarde nas curvas | Erro longe + redução de velocidade |
| Sem comunicação, sem parada, área mínima fixa em pixels | Não atende "parar no box" | Controle, protocolo, parada |

**Resultados:** os testes automáticos passam no PC. Algoritmo: 0,5–0,75 ms contra 0,8–1,8 ms do original, **no PC** [V]. O ganho maior na Jetson deve vir do pipeline de captura, ainda **não medido** [T].
