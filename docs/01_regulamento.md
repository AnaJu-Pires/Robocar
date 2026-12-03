# 01 — Regulamento (categoria Micro)

Fonte: [referencias/regulamento_robocar_race_2026.pdf](referencias/regulamento_robocar_race_2026.pdf).
Em 09/11/2026 o caderno de regras ligado no [site oficial](https://www.robocarrace.com.br/) foi baixado e comparado com o PDF palavra por palavra: **o conteúdo é idêntico** [V].

## 1. Datas e local [V]

* Inspeção e treino: **04/12/2026 (sexta), 14h–22h**. Torneio: **05/12/2026 (sábado)**, a partir das 9h.
* Local: SENAC Santo Amaro, São Paulo (site oficial).
* Prazo de inscrição informado no site: **04/11/2026** (não consta no PDF).

## 2. Requisitos que afetam o projeto

| Requisito (§3.2 e regras gerais) | Consequência no projeto |
|---|---|
| Seguidor de linha; **câmera ou sensor óptico, com ou sem microcontrolador** | Jetson + câmera é permitido |
| Linha **preta de 20 mm** em **fundo claro** (tapete de borracha) | Detectamos pixels escuros. A Nano é o contrário (linha clara) |
| **Cruzamentos, bifurcações e interseções com ângulos ≠ 90°** | Visão por faixas que segue a linha prevista ([04_software.md](04_software.md)) |
| Curvas de **raio mínimo 100 mm**; pista até **20 m** | Limita a velocidade em curva ([03_hardware.md](03_hardware.md#5-velocidade-e-curvas)) |
| Chassi **mín. 50 × 60 mm / máx. 250 × 150 mm** | Projetar o robô **inteiro** dentro de 250 × 150 mm em planta |
| Pneu **Ø 20–113 mm**, **largura 11–45 mm** | Roda de 42 × 19 mm atende. A roda de 34 mm × 6,5 mm **não** atende |
| Motores **3–12 V CC** e **500–7.000 rpm** | N20 6 V 750 rpm em trilho regulado de 7,2 V (≈ 900 rpm em vazio; D-019). A 3S direta (12,6 V) ultrapassaria 12 V |
| **2 ou 4 rodas tracionadas** que tocam a pista | Tração diferencial em 2 rodas |
| Sensoriamento **100 % embarcado**; sem controle remoto nem computação externa | Wi‑Fi/SSH só em testes, nunca nas voltas oficiais |
| Largada dada por um membro da equipe; ninguém toca no robô | Botão de largada na ESP32 (GPIO4, conector J14) |
| **Ao fim, entra no box e para sozinho, senão a volta é inválida** | Parada por linha perdida e por marca escura (configurável) |
| Duas tentativas; saiu da linha = volta perdida | Confiabilidade antes de velocidade |
| Classificação: maior distância; entre quem completa, menor tempo (§4.3) | Completar a volta é o primeiro objetivo |
| "Não serão aceitos robôs comprados"; inspeção no 1º dia | Montagem a partir de componentes; robô pronto em 04/12 |
| Boxes: 220 VAC sem terra | Levar extensão e régua (carregador e fonte) |

## 3. Divergências entre fontes

| Assunto | Fonte A | Fonte B | Como tratamos |
|---|---|---|---|
| Voltas | §1.1: "3 voltas cronometradas; vale a melhor" | §3.2.4: "duas tentativas para completar uma volta" | Planejamos para **2 tentativas** (o caso mais restritivo) |
| Classificação | §1.1/§4.7: menor tempo | §4.3: maior distância e, entre quem completa, menor tempo | São compatíveis: completar vem primeiro |
| Data da regra | Site: "última atualização em 18/06/2026" | Histórico do documento termina em 22/05/2026 | Conteúdo idêntico; sem impacto |
| [github.com/fdmartins/RoboCarRace](https://github.com/fdmartins/RoboCarRace) | Carro 1/8 (servo, ESC, ultrassom, Pico, Jetson) | Não trata da Micro | Referência geral apenas |
| [robocarrace.com.br/category/aprenda](https://www.robocarrace.com.br/category/aprenda/) | Artigos de OpenCV ("Zona de Visão"), ultrassom, ESC | Nada específico da Micro | Sem regras adicionais |

## 4. Perguntas para a organização (robocar.race@gmail.com)

Não presumimos as respostas. Cada uma afeta um parâmetro ou o projeto:

1. **Como o box/chegada é marcado?** A Figura 4 é "meramente ilustrativa" e mostra um losango preto. Afeta `parada.usar_marca` e `visao.marca_frac_escura`.
2. **Bifurcações:** qual ramo seguir, ou ambos levam ao mesmo ponto? Afeta `visao.preferencia_bifurcacao`.
3. **Esfera ou rodízio de apoio passivo** é aceito junto com as 2 rodas tracionadas?
4. **250 × 150 mm** vale para o chassi ou para o robô inteiro? Há limite de altura (mastro da câmera)?
5. **500–7.000 rpm** é medido no eixo de saída do motorredutor? O N20 de 750 rpm é especificado na saída.
6. (Se ainda não feito) Confirmação da **inscrição** da equipe.

### Respostas da organização (28/11/2026, áudio por WhatsApp)

| Pergunta | Resposta | Consequência |
|---|---|---|
| Iluminação própria junto da câmera | **Pode** | fita COB no USB da Jetson (D-040) |
| Esfera de apoio passiva | **Pode** | sem mudança |
| 250 × 150 mm | **São as medidas máximas** (entendemos: o robô inteiro) | chassi v1: 246 × 123 mm; v4: 176 × 143 mm |
| Dimensões do box | "a dimensão do carrinho, **acho** que com **1 cm a mais para cada lado**" | entendemos **≈ 270 × 170 mm** (250 × 150 + 10 mm em cada lado). Incerto ("acho"): **medir no treino de 04/12** |
| Como o box é marcado / onde a linha termina | sem resposta ("as orientações básicas estão no caderno de regras") | **ver no treino**: é o que define o `controle.avanco_s` |
| Qual ramo seguir nas bifurcações | sem resposta | **ver no treino**; hoje `preferencia_bifurcacao` = "reto" |
| Limite de altura; rpm na saída do redutor | sem resposta | sem mudança |

**Parar dentro do box (com a linha terminando na borda de entrada, como na pista de testes):** com o chassi v1
(9,5 cm atrás do eixo e 15,1 cm à frente, 24,6 cm no total) num box de 27 cm, o eixo tem de parar entre 9,5 e
11,9 cm depois da borda de entrada: **2,4 cm de margem**. Somando a distância cega (19,9 cm), o robô precisa andar
**≈ 30,6 cm** depois que a linha some. Com o chassi v4 (17,6 cm) a margem sobe para ~9 cm. A pista de testes deve
usar um box de **27 × 17 cm**.

**Chassi novo (03/12/2026, D-051): 16,5 × 13,5 cm**, eixo a 5,5 cm da traseira. Bem dentro do limite de 250 × 150 mm.
No box de 27 × 17 cm sobram **5,25 cm** à frente e atrás, mas só **1,75 cm de cada lado**: agora a **largura** é a
medida apertada. Centrado, o robô cabe torto até ~13° (13,5 cos θ + 16,5 sen θ ≤ 17); deslocado 1 cm para um lado,
só até ~4°. Na pista, medir também a sobra dos **lados** e se ele parou reto.

