"""Parametros do sistema: valores padrao (fonte unica), arquivo da equipe e calibracao.

Ordem de prioridade:  PADRAO (este arquivo)  <  config/config.json  <  opcoes de linha de comando.
Chaves desconhecidas no config.json geram erro (pega erro de digitacao antes de ir para a pista).
Chaves iniciadas por "_" sao comentarios e sao ignoradas.
"""

import copy
import json
import os
import time

PASTA_JETSON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_REPO = os.path.dirname(PASTA_JETSON)
PASTA_CONFIG = os.path.join(PASTA_JETSON, "config")
PASTA_DADOS = os.path.join(PASTA_REPO, "dados")
ARQ_CONFIG = os.path.join(PASTA_CONFIG, "config.json")
ARQ_CALIBRACAO = os.path.join(PASTA_CONFIG, "calibracao.json")
ARQ_ALINHAMENTO = os.path.join(PASTA_CONFIG, "alinhamento.json")   # make alinhar (camera torta, D-054)

PADRAO = {
    "camera": {
        "fonte": "csi",               # "csi", indice de webcam ("0") ou caminho de video
        "sensor_id": 0,
        "captura_largura": 1280,      # modo do sensor IMX219; 1920x1080@30 era o do codigo original
        "captura_altura": 720,
        "fps": 60,
        "flip_method": 0,             # 0-7 (nvvidconv); 2 = girar 180 graus
        "saida_largura": 320,         # resolucao processada (reducao feita no hardware)
        "saida_altura": 180,
        "exposicao_ns": None,         # ex.: 2000000 = 2 ms (fixa); None = automatica
        "ganho": None,                # ex.: 4; None = automatico
        "trava_auto_exposicao": False,
        "trava_balanco_branco": False,  # awblock: o cinza (Y) muda pouco com o balanco, mas com a luz propria
                                        # vale travar junto com a exposicao (roteiro de testes, etapa 2)
    },
    "visao": {
        "inicio_roi": 0.45,           # fracao da altura onde comeca a regiao analisada
        "calibrar_parado": True,      # esperando a largada, recalibra branco/preto a cada 1 s com o que a camera ve
                                      #   (sem teclado na competicao, 05/12, D-062); false = so a calibracao.json
        "linha_clara": False,         # true = linha BRANCA em fundo PRETO (pista da competicao, 05/12): a imagem e
                                      #   invertida antes de tudo. Usar com limiar_modo "adaptativo" (D-061)
        "n_faixas": 4,                # faixas horizontais (de baixo/perto para cima/longe)
        "limiar_modo": "local",       # "local" (padrao desde 28/11: cantos e sombras nao viram linha) |
                                      # "adaptativo" (limiar unico) | "fixo" | "otsu"
        "fundo_px": 81,               # local: janela do "chao ao redor": > 2x a largura da linha (perto da
                                      #   camera ela chega a ~27 px; com 41 o trecho de baixo sumia, 28/11)
        "fundo_min": 35,              # local: chao mais escuro que isso (canto preto da lente) e ignorado
        "razao_local_max": 0.68,      # local: escuro = abaixo de razao x chao ao redor (razao da calibracao,
                                      #   limitada a este maximo)
        "limiar_fixo": 60.5,          # usado no modo "fixo" (valor do codigo original)
        "razao_limiar_padrao": 0.55,  # limiar/branco quando nao ha calibracao.json
        "razao_min": 0.35,            # limites da razao vinda da calibracao: com contraste baixo
        "razao_max": 0.70,            #   (ex.: 106/66 -> 0,81) quase tudo virava "escuro" (22/11/2026)
        "suavizar_limiar": 0.3,       # fracao do limiar novo aceita por quadro (1 = sem suavizar)
        "percentil_branco": 90,       # percentil da ROI que mede o "branco" atual
        "limiar_min": 15,
        "limiar_max": 220,
        "abertura": True,             # filtro morfologico contra ruido
        "abertura_px": 3,             # tamanho do filtro: some o que tiver menos que isso de espessura. 5 apagava
                                      #   a fita longe e quase deitada (~6 px de altura na imagem), 29/11
        "largura_min_rel": 0.4,       # trecho com espessura media (pixels escuros por linha da faixa) menor que
                                      #   isso x largura tipica da linha nao e candidato (rejunte, risco, veio)
        "frac_coluna": 0.4,           # fracao de pixels escuros para a coluna contar como linha
        "largura_min_px": 2,
        "gap_max_px": 2,              # une trechos separados por reflexo
        "largura_ref_min_frac": 0.04, # piso da largura tipica (~13 px): esperando a largada, maos e sombras
                                      #   deixavam a referencia fina e a linha normal virava "larga" (28/11)
        "passo_max_faixas": 2.5,      # a linha anda no maximo isso x a altura da faixa para o lado entre faixas
                                      #   vizinhas (mais inclinada, ja e larga = cruzamento). Faixas que pulam mais
                                      #   que isso: fica o maior trecho continuo (D-059)
        "exigir_continuacao_sem_historico": True,  # sem historico (largada; depois de perder a linha seguindo em frente,
                                      #   nao no giro), a linha e o trecho que mais sobe pela imagem: pedacos de uma
                                      #   fita atravessada logo a frente nao (D-057, D-058)
        "prever_pelo_quadro_anterior": True,  # previsao de cada faixa: onde ela estava no quadro anterior (D-054);
                                      #   false = extrapolar das faixas de baixo primeiro (como ate 03/12)
        "fator_fundido": 1.5,         # trecho entre fundido e largo x a largura tipica: linha + braco de um X em
                                      #   angulo juntos; a linha e a parte mais perto da previsao (D-054)
        "fator_largo": 2.5,           # largura > fator x largura tipica = faixa "larga" (cruzamento)
        "largura_larga_frac": 0.3,    # ou largura > fracao da imagem
        "curva_deitada": False,       # pista SEM cruzamentos: trecho largo que sai da linha para UM lado so e a linha
                                      #   inclinada no apice da curva (vale o centro dele), nao cruzamento (D-079)
        "curva_deitada_curto_rel": 1.5,  #   lado curto <= isso x largura da linha, a partir da faixa de baixo
        "curva_deitada_max_frac": 0.6,   #   trecho ate essa fracao da imagem (box cheio/borda larga nao)
        "curva_deitada_cheio_max": 0.85, #   e nao macico: linha inclinada 0,53-0,81 do retangulo; placa do logo e mao 0,86+
        "curva_deitada_sem_base": False,  #   sem linha estreita embaixo (linha na diagonal em todas as faixas) tambem
                                      #   vale (D-082; competicao true)
        "ignorar_acima_cruzamento": True,  # faixas alem de uma faixa "larga" (cruzamento/X) nao contam: no
                                      #   cruzamento o robo segue pelo trecho de baixo e, sem ele, reto
        "salto_max_frac": 0.35,       # deslocamento maximo aceito em relacao a posicao prevista (0,25 na D-056 piorou:
                                      #   recusava a linha de verdade; voltou a 0,35 na D-057)
        "salto_quadro_frac": 0.0,     # a linha numa faixa so pode estar ate isso x largura da imagem de onde estava no
                                      #   quadro anterior (x quadros sem ve-la); mais longe e outro trecho da pista.
                                      #   0 = desligado; competicao 0,12 (D-081)
        "preferencia_bifurcacao": "reto",  # "reto" | "esquerda" | "direita"
        "box_cheio_area_frac": 0.0,   # box PREENCHIDO visto de qualquer angulo: a maior mancha ocupa >= isso da
                                      #   regiao analisada (0 = desligado; competicao 0,30; box nas fotos de 05/12:
                                      #   0,31-0,61). Chegando pelo grampo, ele enchia a imagem e nao era visto (D-068)
        "box_cheio_altura_frac": 0.8, #   ... cobre >= isso da altura da regiao
        "box_escuro_rel": 0.0,        # D-085: box PRETO preenchido (pista de linha preta): o box cheio e medido numa
        "box_escuro_solidez": 0.85,   #   mascara propria, preto = abaixo de isso x branco da ROI (0 = usa a mascara da
                                      #   linha; pista de 18:22: 0,45), com essa solidez (a etiqueta do box fura a mancha)
        "antecipa_de": 0.0,           # D-093: sub-faixas acima da ROI (a partir de antecipa_de x altura) que seguem a
        "antecipa_faixas": 3,         #   linha para cima e dizem onde ela esta mais longe ("antecipa", escala do erro),
        "antecipa_janela_frac": 0.15, #   so para a velocidade (o rumo e so pela ROI). 0 = desligado
        "box_escuro_borda_px": 12,    #   ponto de "linha" a ate isso da mancha e a borda borrada do box, nao linha
        "box_cheio_solidez": 0.97,    #   ... e e macica (area / casca convexa): box 1,00; logo do Senac e
                                      #   "Engenharias", com as letras cortando a mancha, 0,91-0,95
        "box_preenchido_frac": 0.0,   # box PREENCHIDO: a borda de entrada so conta com a regiao acima dela branca
                                      #   em >= isso e macica (box_cheio_solidez); sem o box "vazado" pelas laterais.
                                      #   0 = desligado (pista de casa); competicao 0,6. Fotos 05/12: box 0,78-0,84 e
                                      #   solidez 1,00; logo do Senac 0,82 mas solidez <= 0,92; grampo 0,10-0,22 (D-069)
        "box_faixa_max": 1,           # entrada do box: a linha termina numa borda perpendicular que sai >=
        "box_largura_min_frac": 0.45, #   (e tem >= box_largura_min_frac da largura da imagem; as 3 entradas de
                                      #   29/11 tinham 0,67-0,77) e
        "box_lados_rel": 1.5,         #   box_lados_rel x largura da linha para OS DOIS lados, vista ate a faixa
                                      #   box_faixa_max (0 = a de baixo), sem nada estreito continuando acima do
                                      #   miolo dela (cruzamento, X e marca "|" continuam). D-047
        "box_par_centro_frac": 0.1,   # dentro do box: um trecho a esquerda e um a direita (fora de +-10 % do
        "box_par_min_frac": 0.35,     #   centro, separados por >= 35 % da imagem) = laterais; o meio guia o robo
        "marca_frac_escura": 0.45,    # fracao escura da ROI que conta como "marca" (box)
    },
    "controle": {
        "kp": 0.6,
        "kd": 0.05,
        "k_frente": 0.3,              # peso do erro da faixa mais distante (antecipacao)
        "frente_corta_de": 0.0,       # D-084: linha de perto perto da borda (|erro| > isso) e a de longe do OUTRO
        "frente_corta_ate": 0.6,      #   lado (o outro braco do U): o peso de longe cai ate 0 em |erro| = ..._ate,
                                      #   para a camera nao perder a linha. 0 = desligado; competicao 0,35
        "zona_morta": 0.18,           # PWM em que o motor comeca a girar (0,18 nao arranca parado; 0,25 anda):
                                      #   velocidades abaixo sao ACIMA dela: PWM = 0,18 + 0,82 x v (D-043)
        "v_max": 0.15,                # -> PWM 0,30 (~24 cm/s, medido); 28/11: PWM 0,35 rapido demais
        "v_min": 0.22,                # -> PWM 0,36. 03/12: com 0,10 (PWM 0,26) ele freava na curva ate parar e
                                      #   nao vencia mais o atrito (D-052)
        "giro_max": 0.35,             # |correcao u| maxima (esquerda = v + u, direita = v - u)
        "roda_dentro_min": 0.10,      # a roda de dentro nunca fica abaixo disso (nem re, nem 0 = freio na ESP32):
                                      #   03/12: com 0,02 ela ficava parada e o robo girava "arrastando" sobre ela (D-052)
                                      #   o que faltar vai para a roda de fora. Ate 29/11 era |u| <= 0,7 x v
                                      #   (giro_max_frac), que tirava a forca de virar na curva (D-046)
        "freio_dentro_max_s": 0.0,    # roda de dentro em 0 (freio) seguindo a linha por mais que isso: passa a
        "roda_dentro_apos_freio": 0.0,  #   roda_dentro_apos_freio. 0 = sem limite. Competicao 0,6 s e 0,10 (D-080)
        "roda_fora_max": 1.0,         # a roda de fora da curva nunca passa disso. 05/12: chegava a 0,86 nas curvas
                                      #   fechadas (o que falta a de dentro vai para ela) contra 0,49 na reta (D-066)
        "ki": 0.3,                    # integral do erro: compensa um motor mais fraco (o robo puxava para a
        "i_max": 0.15,                #   esquerda com as rodas iguais, 28/11); contribuicao max ki x i_max
        "trim": 0.0,                  # > 0: mais forca na roda esquerda; < 0: na direita (teste de reta, D-044)
        "severidade_max": 0.6,        # erro a partir do qual a velocidade cai para v_min
        "v_reta": 0.0,                # velocidade maxima numa RETA CONFIRMADA (0 = desligado; so v_max). D-070:
        "reta_confirma_s": 0.25,      #   reta = linha perto do meio (severidade ate reta_sev) nos ultimos
        "reta_sev": 0.12,             #   reta_confirma_s e vista ate a faixa reta_faixas (3 = as duas de longe);
        "reta_faixas": 3,             #   a roda de fora pode ir ate v_reta. Sai disso na hora em que a curva aparece
        "giro_pela_velocidade": False,  # acima de v_max (reta confirmada) a correcao e o giro_max crescem com
                                      #   v / v_max: w = v x curvatura (D-072). False = como antes
        "prever_s": 0.0,              # freia pela tendencia do erro_longe: severidade = |erro_longe previsto daqui
                                      #   a prever_s| se estiver se afastando do meio (0 = desligado). D-070
        "sev_decai": 0.0,             # a severidade que vale para a velocidade segura o pico e cai so isso por s
                                      #   (num S nao acelera entre as curvas; 0 = desligado). D-070
        "acel_max": 2.0,              # subida maxima da velocidade comum (fracao do PWM por s; 0 = sem limite).
                                      # 2,0/s ~ 0,4 g com a roda de 42 mm: abaixo de 0,47 g, onde o chassi v3 empina
        "reto_max_erro": 0.25,        # linha some com |erro| e |erro_longe| ate isso = "indo reto" -> AVANCANDO
        "reto_historico_quadros": 8,  # cruzamento: o pior |erro|/|erro_longe| destes ultimos quadros decide
        "reto_historico_s": 0.4,      # linha some sem cruzamento: so e "indo reto" (fim da linha/box) se o erro
                                      #   ficou ate reto_max_erro nisso tudo. 05/12: saindo da curva fechada so
                                      #   restava a ponta da linha em +0,21 por 12 quadros; 0,25 s antes, +0,62 (D-065)
        "cruzamentos": True,          # false = pista SEM cruzamentos (05/12): linha deitada nunca e "cruzamento a
                                      #   seguir reto"; perdeu a linha numa curva -> gira atras dela (D-061)
        "cruzamento_exige_continuacao": False,  # com cruzamentos: so e cruzamento (segue reto, ignora os bracos dos
        "cruzamento_memoria_s": 0.8,  #   lados) se a visao viu a linha continuar acima da faixa larga nos ultimos
                                      #   cruzamento_memoria_s; senao a faixa larga e a linha deitada de uma curva e a
                                      #   linha de um lado manda girar para ela. Pista oficial: true (D-071)
        "reto_max_erro_cruzamento": 0.5,  # linha some num cruzamento: segue reto so se |erro| e |erro_longe| ate
                                      #   isso; acima, era curva (marca logo antes da curva, 29/11) -> BUSCANDO
        "avanco_s": 1.65,             # AVANCANDO: segue reto ate isso sem linha e para ("fim da linha" = box).
                                      # Distancia cega MEDIDA em 28/11: a linha some da imagem 19,9 cm a frente
                                      # do eixo (18,6 cm nos cantos). Para o eixo parar ~10,7 cm dentro do box
                                      # (chassi v1, box 27 cm) sao ~30,6 cm: a v_avanco 0,10 (PWM 0,26,
                                      # ~18,5 cm/s) -> 1,65 s. avanco_s = 0,306 / velocidade em m/s.
                                      # 0 = desliga (volta ao comportamento antigo: girar)
        "avanco_cm": 31.0,            # com encoder: AVANCANDO para depois de andar isso (mais confiavel que o tempo:
                                      #   29/11 a 0,10 ele andou so ~12 cm em 1,65 s). 0 = usa so avanco_s
        "pulsos_por_cm": 36.0,        # encoder (medido em 28/11: 1257 pulsos em 35 cm); 0 = sem encoder
        "box_cm": 37.5,               # com encoder: depois de reconhecer a entrada do box (borda na faixa 0 ou 1,
                                      #   ~25 cm a frente do eixo), anda isso e para. Meta: eixo ~10,7 cm depois da
                                      #   borda de entrada. Parou antes: aumente; passou: diminua. 29/11: 36 -> traseira
                                      #   ~1 cm em cima da borda numa de 3 voltas -> 37,5 (D-048)
        "avanco_max_s": 8.0,          # com encoder: seguranca, AVANCANDO nunca passa disso (a v_avanco 0,10 ele
                                      #   andou ~7,5 cm/s em 29/11: 36 cm ~ 5 s)
        "destravar_apos_s": 0.3,      # rodas comandadas e encoder parado por isso: soma forca aos poucos
        "destravar_taxa": 1.5,        #   (por s) ate destravar_max, ate o robo se mexer (29/11: ficou 8 s parado
        "destravar_max": 0.5,         #   na largada ate um empurrao). Sem resposta por destravar_desiste_s com a
        "destravar_desiste_s": 1.5,   #   forca maxima, desiste ate a proxima largada. destravar_max 0 = desliga
        "destravar_tranco_s": 0.0,    # D-085: mandando virar, com a forca extra no maximo e a imagem parada (degrau da
        "destravar_tranco_periodo_s": 0.5,  #   pista), as duas rodas vao a 1,0 por isso a cada periodo, sem desistir.
        "destravar_imagem_s": 0.5,    #   Imagem parada: perto e longe variando <= destravar_imagem_var nessa janela.
        "destravar_imagem_var": 0.04, #   0 = desligado; pista de 18:22: 0,15 s
        "fora_saida_reta_s": 0.0,     # D-091: ate isso depois da ultima reta confirmada, virando forte (roda de dentro
        "fora_saida_reta_max": 0.45,  #   freada), a roda de fora fica ate fora_saida_reta_max (freia o embalo). 0 = nao
        "zonas_rapidas": [],          # D-097: [[de, ate], ...] cm desde a largada (encoder): curvas mais rapidas, com
        "zona_rapida_v_min": 0.0,     #   v_min e severidade_max no minimo estes (pista conhecida). [] = desligado
        "zona_rapida_sev_max": 0.0,   #   Ou [de, ate, v_min, sev_max] e, opcionais (D-101), v_max e roda_fora_max da zona
        "zona_lenta_v": 0.0,          # D-096: de zona_lenta_de a zona_lenta_ate cm desde a largada (encoder), velocidade
        "zona_lenta_de": 0.0,         #   no maximo zona_lenta_v (pista conhecida: antes do U do fim da reta longa).
        "zona_lenta_ate": 0.0,        #   0 = desligado
        "zona_lenta_fora_max": 0.0,   # D-100: nesse trecho, a roda de fora no maximo isso (0 = roda_fora_max)
        "zonas_lentas": [],           # D-103: outros trechos lentos [[de, ate, v], ...], cada um como a zona lenta
                                      #   (ex.: o grampo depois da reta). [] = desligado
        "saidas_reta": [],            # D-102: [[de, ate], ...] cm desde a largada: saidas de curva para uma reta (pista
        "saida_sev_decai": 0.0,       #   conhecida). Nelas a severidade segurada cai saida_sev_decai por s e a reta
        "saida_reta_confirma_s": 0.0, #   confirma em saida_reta_confirma_s (0 = os de sempre). [] = desligado
        "re_so_direita": False,       # D-094: roda_dentro_min/busca_roda_dentro < 0 (re) so na roda direita
        "antecipa_peso": 0.0,         # D-093: |antecipa| da visao x isso entra na severidade (so freia; 0 = nao)
        "antecipa_v_de": 0.0,         # D-099: quanto mais rapido, mais alto ele olha: com a velocidade comum acima
        "antecipa_v_ate": 0.0,        #   de antecipa_v_de, vale o maior |desvio| das sub-faixas acima da ROI
        "antecipa_v_peso": 1.0,       #   (visao.antecipa_*) ate a fracao (v - de) / (ate - de) delas (de ate em
        "antecipa_v_zona": [],        #   diante, todas), x antecipa_v_peso, na severidade (so freia). Zona [de, ate]
                                      #   em cm desde a largada: so nela ([] = a volta toda). 0 = desligado
        "fora_saida_cm_s": 0.0,       # D-092: tambem depois de andar quase reto acima disso pelo encoder (cm/s). 0 = nao
        "quadro_ref_s": 0.0,          # D-088: intervalo entre quadros normal (60 fps = 0,0167 s). Mais lento que isso
        "quadro_fator_min": 0.5,      #   (Jetson ocupada), correcao e velocidade acima de v_min x ref/intervalo, ate o
                                      #   minimo quadro_fator_min. 0 = desligado
        "box_janela": 4,              # ... em N dos ultimos box_janela quadros (03/12: chegando torto, piscou
                                      #   sim/nao/sim/nao e nunca deu 2 seguidos)
        "box_quadros": 2,             # entrada do box vista em N quadros seguidos -> AVANCANDO ate parar, sem
                                      #   voltar a seguir a linha (o contorno do box virava "linha", 29/11, D-047)
        "box_tempo_minimo_s": 2.0,    # entrada do box so conta depois disso desde a largada
        "box_erro_max": 9.0,          # entrada do box so conta seguindo com |erro| ate isso (box de verdade em
                                      #   casa: ate 0,35; box falso na pista oficial 05/12: -0,97). 9 = desligado
        "box_apos_busca_s": 0.0,
        "box_cheio_quadros": 3,       # box preenchido (visao.box_cheio) em N quadros seguidos, sem linha fina a vista
                                      #   e so com cruzamentos false -> anda box_cheio_cm e para (D-068)
        "box_cheio_cm": 25.0,         #   a mancha ja chega na borda de baixo da imagem: a borda do box esta a ~14 cm
                                      #   do eixo; + 10,75 para o eixo ficar no meio de um box de 27 cm      # ... e nao antes disso depois de uma busca (o falso veio 0,05 s depois)
        "box_kp": 0.6,                # dentro do box: corrige para o meio entre as laterais (03/12: parou torto,
        "box_giro_max": 0.15,         #   roda direita em cima da lateral); |correcao| <= box_giro_max. 04/12: com
                                      #   0,3/0,08 o meio ficou em -0,22 o trecho todo e a roda direita saiu 0,5 cm
        "readquirir_centro": 0.30,    # linha perdida: girando para um lado, so aceita linha desse lado ou perto do
                                      #   centro; seguindo reto (cruzamento), so com |erro| ou |erro_longe| <= isso.
                                      #   03/12: pegava outro trecho da pista e cortava caminho
        "box_cancelar_erro": 0.3,     # box falso: depois de "entrar", linha no centro (|erro| <= isso) em >=
        "box_cancelar_faixas": 3,     #   box_cancelar_faixas faixas por box_cancelar_quadros quadros seguidos
        "box_cancelar_quadros": 3,    #   -> volta a seguir. 30/11: 174 e 268 quadros nos 2 falsos; 0 nos 3 de verdade
        "v_avanco": 0.15,             # velocidade maxima ao seguir reto sem linha (PWM 0,30). 30/11: com 0,10
                                      #   (PWM 0,26) ele se arrastava a ~4 cm/s na pista nova
        "v_busca": 0.40,              # giro no lugar ao perder a linha (PWM 0,51). 29/11: com 0,27 (PWM 0,40) o
                                      #   giro para a esquerda nao saia do lugar (encoder parado) (D-046)
        "busca_roda_dentro": -1.0,    # roda de dentro do giro de busca, em fracao de v_busca: -1 = gira no lugar;
                                      #   0 = freada, gira em volta dela. 05/12: a roda esquerda nao dava re na
                                      #   pista oficial e o giro para a esquerda nao girava (D-066)
        "busca_rampa": 0.0,           # sem achar a linha em busca_rampa_apos_s, a roda de fora do giro ganha isso
        "busca_rampa_apos_s": 0.3,    #   por s ate busca_v_max (0 = desligado). 05/12: no grampo, girando em volta
        "busca_v_max": 0.75,          #   da roda freada com a outra a 0,40, ficou 1,5 s sem sair do lugar (D-070)
        "busca_borda_s": 0.0,         # a linha sumiu pela borda (|erro| >= busca_borda_erro): nesse tempo da busca so
        "busca_borda_erro": 0.6,      #   vale linha do lado do giro com erro x lado >= busca_borda_min (a do meio e o
        "busca_borda_min": 0.3,       #   trecho vizinho). 0 = desligado; competicao 0,4 s (D-081)
        "buscas_memoria": [],         # D-104: [[de, ate, lado], ...] cm desde a largada (lado 1 = direita, -1 =
        "busca_memoria_v": 0.0,       #   esquerda): onde a linha sempre some. Ali, girando para esse lado, a roda
                                      #   de fora da busca fica em busca_memoria_v desde o inicio (0 = desligado)
        "ancora_busca": [],           # D-105: [de, ate, cm]: na 1a busca com a distancia entre de e ate, ela passa
                                      #   a valer cm (o U, onde a linha sempre some). [] = desligado
        "busca_inverter_s": 0.0,      # sem achar a linha nisso, a busca inverte o lado (uma vez; 0 = nunca). D-073
        "busca_lado_longe": False,    # D-098: seguindo, com a faixa de longe do lado oposto ao da de perto e mais
                                      #   longe do meio (linha atravessada indo para la), o lado da busca e o da de
                                      #   longe. False = so a de perto (como antes)
        "busca_lado_longe_perto": 0.35,  #   so com |erro de perto| ate isso (na borda, a de longe do outro lado e o
                                      #   outro braco do U, D-084)
        "tempo_busca_s": 1.5,         # linha perdida por mais tempo -> PARADO
        "readquirir_faixas": 2,       # linha perdida (BUSCANDO/AVANCANDO): so volta a seguir com a linha em
        "readquirir_quadros": 2,      #   >= N faixas por >= M quadros seguidos. 28/11: o robo "achava" a linha
                                      #   num pedaco de sombra ou no canto da imagem, numa faixa so
        "readquirir_uma_faixa_quadros": 0,  # D-084: girando (BUSCANDO), a linha do lado certo numa faixa so por
                                      #   N quadros seguidos tambem vale (giro travado com ela a vista, 17:55:
                                      #   0,9 s parado). 0 = desligado; competicao 12 (0,2 s)
        "readquirir_uma_faixa_var": 0.05,   #   ... com o erro variando no maximo isso entre quadros (parada)
        "margem_centro": 0.12,        # so para o rotulo ESQUERDA/RETO/DIREITA
    },
    "parada": {
        "usar_marca": False,          # ligar quando soubermos como o box e marcado
        "tempo_minimo_s": 5.0,        # ignora marcas logo apos a largada
        "frames_confirmacao": 3,
        "atraso_s": 0.0,              # tempo entre ver a marca e parar
        "freio_s": 0.5,               # ao parar: motores em zero ARMADO (= freio) antes de desarmar (roda solta)
    },
    "bateria": {
        "desligar_jetson_s": 30.0,    # ESP32 em FALHA_BATERIA (< 9,6 V por 2 s) por este tempo: desliga a Jetson
                                      # (senao ela segue puxando ~1 A e a LiPo passa de 9 V). 0 = nao desliga
    },
    "esp32": {
        "porta": None,                # ex.: "/dev/ttyUSB0"
        "baud": 115200,
        "trocar_motores": False,      # true = motores ligados nos conectores trocados: a Jetson troca esquerda
                                      # e direita (comandos e encoders). Conferir com as rodas no ar:
                                      # make movimento OPCOES="--armar --lados" (29/11/2026, D-045)
    },
    "experimento": {
        "cadencia_hz": 0.0,           # D-108: imita a Jetson lenta (segura cada quadro ate este ritmo). 0 = desligado;
                                      #   so para os testes controlados (make teste)
    },
    "exibicao": {
        "janela": True,
        "a_cada_n_frames": 2,
        "imprimir_hz": 2.0,
    },
}


class ErroConfiguracao(ValueError):
    pass


def _mesclar(base, novo, caminho=""):
    for chave, valor in novo.items():
        if chave.startswith("_"):
            continue
        if chave not in base:
            raise ErroConfiguracao("parametro desconhecido: %s%s" % (caminho, chave))
        if isinstance(base[chave], dict):
            if not isinstance(valor, dict):
                raise ErroConfiguracao("%s%s deve ser uma secao {...}" % (caminho, chave))
            _mesclar(base[chave], valor, caminho + chave + ".")
        else:
            base[chave] = valor
    return base


def carregar_config(caminho=None, ajustes=None):
    """PADRAO + config.json (se existir) + ajustes (dict aninhado)."""
    cfg = copy.deepcopy(PADRAO)
    caminho = caminho or ARQ_CONFIG
    if os.path.exists(caminho):
        with open(caminho, "r") as f:
            try:
                _mesclar(cfg, json.load(f))
            except ErroConfiguracao as e:
                raise ErroConfiguracao("%s: %s" % (caminho, e))
    if ajustes:
        _mesclar(cfg, ajustes)
    return cfg


def carregar_calibracao(caminho=None):
    """Dicionario da calibracao ou None se ainda nao foi feita."""
    caminho = caminho or ARQ_CALIBRACAO
    if not os.path.exists(caminho):
        return None
    with open(caminho, "r") as f:
        return json.load(f)


def carregar_alinhamento(caminho=None):
    """Onde a linha aparece em cada faixa com o robo centrado e reto (make alinhar), ou None."""
    caminho = caminho or ARQ_ALINHAMENTO
    if not os.path.exists(caminho):
        return None
    with open(caminho, "r") as f:
        return json.load(f)


def salvar_alinhamento(centros_frac, caminho=None):
    dados = {"centro_faixas_frac": [round(float(c), 4) for c in centros_frac],
             "data": time.strftime("%Y-%m-%d %H:%M:%S")}
    with open(caminho or ARQ_ALINHAMENTO, "w") as f:
        json.dump(dados, f, indent=2)
    return dados


def camera_com_calibracao(cfg_camera, calib):
    """Exposicao/ganho escolhidos no calibrar.py (teclas E/G) e salvos na calibracao.json.

    A calibracao (branco/preto) so vale com a mesma exposicao; por isso ela fica junto. O config.json
    tem prioridade: se 'camera.exposicao_ns' estiver definido la, a calibracao nao muda nada.
    Devolve (cfg_camera, texto) - texto vazio se nada mudou.
    """
    cam = dict(cfg_camera)
    if not calib or cam.get("exposicao_ns") or not calib.get("exposicao_ns"):
        return cam, ""
    cam["exposicao_ns"] = int(calib["exposicao_ns"])
    if calib.get("ganho") and not cam.get("ganho"):
        cam["ganho"] = calib["ganho"]
    cam["trava_balanco_branco"] = True
    return cam, "exposicao %.1f ms, ganho %s (da calibracao)" % (
        cam["exposicao_ns"] / 1e6, cam["ganho"] if cam.get("ganho") else "auto")


def salvar_calibracao(branco, preto, extras=None, caminho=None):
    if branco <= preto:
        raise ValueError("branco (%.1f) deve ser maior que preto (%.1f)" % (branco, preto))
    limiar = (branco + preto) / 2.0
    dados = {
        "branco": round(float(branco), 1),
        "preto": round(float(preto), 1),
        "limiar": round(float(limiar), 1),
        "razao": round(float(limiar / branco), 4),  # usada pelo limiar adaptativo
        "data": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if extras:
        dados.update(extras)
    caminho = caminho or ARQ_CALIBRACAO
    with open(caminho, "w") as f:
        json.dump(dados, f, indent=2)
    return dados


def arquivo_de_dados(subpasta, extensao, nome=None):
    """Caminho em dados/<subpasta>/ com nome automatico por data/hora."""
    pasta = os.path.join(PASTA_DADOS, subpasta)
    if not os.path.isdir(pasta):
        os.makedirs(pasta)
    nome = nome or time.strftime("%Y%m%d_%H%M%S")
    return os.path.join(pasta, "%s.%s" % (nome, extensao))
