# Pista de exemplo da competição (estilo da Figura 4 do regulamento)

![Pista](pista.png)

Não é a pista oficial (ela só é conhecida no dia). É uma pista **possível**, feita com o que o regulamento mostra:
Figura 4 (círculo grande + círculo pequeno ligados por 2 retas que se cruzam, losango preto no ponto de largada/box) e
os elementos da Figura 3 e do §3.2.3.

| Elemento | Onde |
|---|---|
| Curva em S (raio 300 mm) | logo depois da largada (ponto verde) |
| Losango preto (box) | no topo do círculo grande: o robô passa por ele no começo e tem de **parar** nele no fim |
| Bifurcações tangentes | onde as retas saem do círculo grande e entram no pequeno: o robô tem de **seguir reto** (sair pela reta) |
| Interseção fora de 90° | as 2 retas se cruzam a ~72° |
| Cruzamentos de 90° | a reta vertical corta o círculo pequeno em cima e embaixo |
| Raio mínimo | 150 mm (círculo pequeno); a regra permite até 100 |

Rota: 6,9 m (a regra permite até 20 m). Área: 3,4 × 2,0 m. Arquivos: `pista.json` (`tracos_mm` = tudo o que está
pintado; `centro_mm` = o caminho certo, usado pelo simulador para medir o progresso; `marcas_mm` = o losango),
`pista.png` (1 px = 1 mm), `pista.svg`. Refazer ou mudar medidas: `python3 gerar.py`.

```bash
cd jetson && python3 simular_pista.py --pista pistas/competicao_exemplo/pista.json
```

**Para fazer com fita:** [planta_para_fita.pdf](planta_para_fita.pdf) (todas as medidas em cm, do canto de cima à esquerda).
