# Artigo CROS 2027 (rascunho)

Tema: *When the Camera Cannot See Far Enough* (análise do tempo de volta + velocidade por posição pela odometria).
Regras: 6 páginas com referências, IEEE conference, inglês, revisão dupla-cega, prazo 14/12/2026 (CMT).

```bash
python3 artigo/analise/figuras_preliminares.py   # figuras PRELIMINARES (dados copiados de docs/06_testes.md e D-095)
cd artigo && latexmk -pdf main.tex
```

No PDF: vermelho = TODO; azul = número tirado das anotações de teste, a refazer a partir dos CSV de `dados/logs/`.

## Falta
- CSV das corridas de 04–05/12 (`dados/logs/`) para refazer as figuras e a decomposição do tempo de volta.
- Medir ou estimar: alcance da área analisada (d_h), latência (tau), desaceleração (a), velocidade no grampo (v_c).
- Foto do robô e um quadro da câmera com as faixas; desenho da pista.
- Conferir todas as referências de `refs.bib`.
- Opcional, se o robô estiver montado: teste A/B alternando com e sem zonas, com a mesma bateria.
