# Pista do laboratório (foto de 30/11/2026)

![Pista](pista.png)

Tirada da foto das 2 placas no chão: perspectiva corrigida pelos cantos das placas (as 2 juntas dão 1:2, ou seja,
cada placa é quadrada) e escala pela largura da fita (**20 mm**). Resultado: placas de **~1,12 × 1,12 m**,
**2,55 m de linha**, um laço com **cruzamento em 90°** e **raio mínimo de 124 mm** (a regra pede ≥ 100 mm). A linha
começa na borda esquerda da placa de cima (verde) e acaba na emenda das placas (vermelho); a placa de baixo está sem fita.

**Se a placa medir diferente de 1,12 m** (a fita pode ser de 19 mm), multiplique as coordenadas por
(medida real ÷ 1123). O resto não muda.

| Arquivo | O que é |
|---|---|
| `pista.json` | linha central em mm (x para a direita, y para baixo, origem no canto de cima à esquerda), a cada 5 mm |
| `pista.png` | vista de cima, 1 pixel = 1 mm, grade de 10 cm |
| `pista.svg` | a mesma em vetor (mm), para imprimir ou abrir em CAD |
| `foto_retificada.png` | a foto com a perspectiva corrigida (referência) |

## Simular o código

```bash
cd jetson && python3 simular_pista.py
```

Roda a `visao` e o `controle` de verdade num carro virtual (câmera do chassi v4 a 45°, atraso de 60 ms, rampa da
ESP32). Opções: `--v-max`, `--ajuste controle.kp=0.4`, `--atraso-ms`, `--angulo`, `--video sim.mp4`. Grava a
trajetória em `dados/simulacao.png`. A câmera simulada é **pinhole** (a real é olho de peixe e vê mais dos
lados): use para **comparar** mudanças, não como resultado final.
