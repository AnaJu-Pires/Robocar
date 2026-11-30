"""Manual de montagem com imagens (gera ../manual/manual_montagem.pdf e uma imagem por passo).

Cada passo mostra o carro do modelo 3D ate aquele ponto: pecas NOVAS na cor normal, as ja montadas apagadas. As
imagens saem do mesmo modelo que gera o DXF, entao batem com as pecas cortadas.
  python3 manual.py
"""
import os
import textwrap
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

import modelo
import render
import gerar

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, '..', 'manual')

# grupos de pecas (prefixos dos nomes do modelo)
PISOS = ('piso_traseiro', 'piso_dianteiro')
PAREDES = ('parede_berco', 'parede_frente')
CHAVE = ('chave_geral', 'chave_moldura')
MOTORES = ('motor_', 'redutor_', 'eixo_', 'encoder_', 'conector_motor_', 'suporte_motor_', 'roda_')
ESFERA = ('esfera_',)
XL = ('xl4016_', 'bornes_xl', 'espacador_xl', 'zener_vm')
BATERIA = ('bateria', 'par_xt60', 'pino_trava')
ANDAR2 = ('andar2', 'pilar_')
JETSON = ('jetson_', 'espacador_jetson', 'plugue_p4', 'plugue_usb_a')
DIST = ('placa_fusivel', 'espacador_dist', 'fusivel_5x20', 'diodo_protecao')
ANDAR3 = ('andar3', 'poste_mastro', 'travessa_mastro')
ESP = ('placa_esp32', 'esp32_devkit', 'barras_esp32', 'drv8833', 'c470', 'plugue_usb_esp32')
BOTAO = ('botao_',)
CAMERA = ('orelha_camera', 'placa_camera', 'placa_luz', 'luz_cob', 'espacador_camera', 'camera_')
CABOS = ('cabo_',)
SUBIR2 = ANDAR2 + JETSON + DIST                     # vista explodida do "sanduiche"
SUBIR3 = ANDAR3 + ESP + BOTAO + CAMERA

PASSOS = [
    dict(t='Pisos', novos=PISOS, ang=(38, -55),
         txt=['Encaixe o piso dianteiro sobre o traseiro (as abas se sobrepoem).',
              'Una os dois com 2 parafusos M3 x 10 + porca.',
              'Antes de tudo: fure a mao as marcas gravadas (XL4016 3,5 mm; esfera 3,0 mm; suportes dos motores 2,5 mm).']),
    dict(t='Paredes do andar 1', novos=PAREDES, ang=(38, -55),
         txt=['Encaixe as paredes do berco (tras, frente, esquerda) e as 2 paredes da frente nos rasgos dos pisos.',
              'Ponha uma porca M3 em cada bolso das paredes da frente (um pingo de super cola na borda).',
              'Conferiu a seco? Cola branca nos encaixes. NAO cole nada no andar 2.']),
    dict(t='Chave geral', novos=CHAVE, ang=(26, 135),
         txt=['Encaixe a chave KCD1 no recorte da parede de tras do berco, por fora, ate travar.',
              'ON para cima. (Se apertar, lixe o recorte; ele foi cortado 0,2 mm menor de proposito.)']),
    dict(t='Motores, rodas e esfera', novos=MOTORES + ESFERA, ang=(28, -50),
         txt=['Motor no suporte; suporte no piso traseiro com M2 x 16 + porca. Rodas no eixo.',
              'Esfera no piso dianteiro: M2,5 x 10 por baixo, porca em cima.',
              'Na mesa, as 2 rodas e a esfera tem de tocar juntas.']),
    dict(t='XL4016 e zener', novos=XL, ang=(48, -40),
         txt=['XL4016 ja regulados na bancada, SEM carga: #1 = 5,2 V (Jetson), #2 = 7,2 V (motores).',
              'Bornes virados para o eixo (para tras); #1 a esquerda, #2 a direita.',
              'Cada furo: M3 x 12 por cima, 2 porcas M3 empilhadas entre o XL4016 e o MDF, porca por baixo.',
              'Fita isolante em cima dos dissipadores (as porcas da Jetson ficam 4 mm acima).',
              'Zener 1N5346B: vai no borne OUT do #2 junto com os fios do VM (passo 9), corpo deitado no piso.']),
    dict(t='Lugar da bateria', novos=BATERIA, ang=(30, -125),
         txt=['A bateria entra deitada atras das rodas, pelo lado DIREITO, e trava com o pino em L (prego de 3 mm).',
              'O XT60 fica em pe na ponta direita. A bateria so entra no fim (passo 12); aqui e so para ver o lugar.']),
    dict(t='Andar 2, fora do carro', novos=ANDAR2 + JETSON + DIST, so=ANDAR2 + JETSON + DIST, ang=(40, -55),
         txt=['Cole os 4 pilares (porcas presas em cima).',
              'Jetson: 4 espacadores M2,5 cortados para 6 mm, pino pelo furo e porca por baixo; Jetson por cima com',
              'os parafusos M2,5 x 6 do kit, PORTAS PARA TRAS. Ela tem de entrar agora (depois nao passa).',
              'Placa de distribuicao em 2 espacadores M3 de 10 mm: o da frente com porca por baixo; o de TRAS',
              'colado (pino cortado rente), porque fica 2,8 mm acima da chave. Fusivel ainda fora.',
              'Solde os fios na placa (pigtail 132, chave 91 + 91, XL1 151, XL2 145, VBAT 177 mm) e passe as pontas',
              'pelos furos para baixo. Fio do P4 (118 mm): passe de cima para baixo e so depois solde o plugue.']),
    dict(t='Andar 3, fora do carro', novos=ANDAR3 + ESP + BOTAO, so=ANDAR3 + ESP + BOTAO, ang=(40, -55),
         txt=['Placa da ESP32: M3 x 16 por cima, 2 porcas M3 empilhadas como espacador, porca por baixo.',
              'USB-C para tras, borda dos motores para a frente.',
              'Botao de desligar: colado por cima (furo de 5 mm para os fios) ou de painel (furo de 12 mm, porca por baixo).',
              'Cole os 2 postes do mastro e a travessa entre eles.',
              'Fios do VM (soldados na placa): passe as pontas de cima para baixo pelos furos do VM.']),
    dict(t='O sanduiche: ligar tudo embaixo', novos=(), explodir=True, ang=(22, -50),
         txt=['Segure o andar 2 acima do carro e o andar 3 solto em cima dele (outra pessoa ajuda).',
              'Ligue embaixo, ANTES de baixar: VM + zener no OUT do XL4016 #2; par XL1 no IN do #1; fio do P4 no OUT',
              'do #1; par XL2 no IN do #2; fios da chave nos terminais; solde o XT60 no pigtail (confira com o da bateria).',
              'Cabos dos motores pelos furos atras da Jetson, ligados nos encoders.',
              'Baixe o andar 2 e aperte 4 M3 x 12 nas porcas das paredes.',
              'Com o andar 3 ainda levantado: P4 no J25 da Jetson (jumper J48), flat da camera no CSI, botao no J41 (17, 18, 20).']),
    dict(t='Fechar o andar 3', novos=SUBIR3[:0] + ANDAR3 + ESP + BOTAO, ang=(30, -55),
         txt=['Encaixe o andar 3 nos pilares e aperte 4 M3 x 12 nas porcas presas.',
              'Cabos dos motores em J10/J12 (esquerdo) e J11/J13 (direito); VBAT (Dupont) em J1.']),
    dict(t='Camera e luz', novos=CAMERA, ang=(22, -40),
         txt=['Camera NA FRENTE da placa da camera: M2 x 16 pela frente, 3 porcas M2 empilhadas atras da camera, MDF, porca.',
              'Flat preso na camera antes; ele sai por baixo, entre a camera e o MDF.',
              'Luz: 2 pedacos de fita COB de 25 mm colados na placa da luz, no cabo USB (sem o controle de toque).',
              'Placas entre as orelhas; orelhas nos postes com pivo M3 x 10 e trava M3 x 12. Comece em 45 graus.']),
    dict(t='Cabos e bateria', novos=CABOS, ang=(26, -52), tudo=True,
         txt=['USB Jetson -> ESP32 e Jetson -> luz; o cabo da luz sobe por tras da camera com 3 abracadeiras.',
              'Abracadeiras nos outros fios, nenhum encostando na roda. Gire a camera de 25 a 65 graus: nada bate.',
              'PRIMEIRA VEZ: sem bateria, multimetro (sem curto). Depois fusivel, bateria, SEM Jetson e SEM ESP32:',
              'chave ON, LED verde, 5,2 V no P4 e 7,2 V em J2/J3, zener frio. So entao ligue a Jetson e a ESP32.']),
]


def itens_nomeados(m):
    _, itens = gerar.montagem(m)
    nomes = [n for n, _, _ in modelo.chapas_3d(m)] + [p['nome'] for p in m.compradas] + \
            [p['nome'] for p in modelo.camera_compradas(m, m.P['CAM_ANG_NOMINAL'])] + ['cabo_' + cb['nome'] for cb in m.cabos]
    assert len(nomes) == len(itens)
    return list(zip(nomes, itens))


def desenhar(tri_novos, tri_velhos, arq, ang, lim, titulo):
    fig = plt.figure(figsize=(10, 6.6), dpi=130)
    ax = fig.add_subplot(111, projection='3d')
    luz = np.array([0.35, -0.45, 0.82]); luz /= np.linalg.norm(luz)
    polys, cores = [], []
    for grupo, apagar in ((tri_velhos, True), (tri_novos, False)):
        for t, c in grupo:
            n = np.cross(t[1] - t[0], t[2] - t[0]); nn = np.linalg.norm(n)
            k = 0.5 + 0.5 * abs(np.dot(n / nn, luz)) if nn > 1e-9 else 0.8
            if apagar:
                g = 0.80 + 0.12 * k; polys.append(t); cores.append((g, g, g, 0.35))
            else:
                polys.append(t); cores.append((c[0] * k, c[1] * k, c[2] * k, 1.0))
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cores, edgecolors='none', linewidths=0))
    lo, hi = np.array(lim[0]), np.array(lim[1])
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(tuple(hi - lo)); ax.view_init(elev=ang[0], azim=ang[1]); ax.set_axis_off()
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(arq, facecolor='white'); plt.close(fig)
    from PIL import Image                                  # corta o branco em volta
    im = Image.open(arq).convert('RGB'); a = np.asarray(im)
    ys, xs = np.nonzero((a < 245).any(axis=2))
    if len(xs):
        m_ = 25
        im.crop((max(0, xs.min() - m_), max(0, ys.min() - m_), min(a.shape[1], xs.max() + m_),
                 min(a.shape[0], ys.max() + m_))).save(arq)


def principal():
    os.makedirs(SAIDA, exist_ok=True)
    m = modelo.construir()
    todos = itens_nomeados(m)
    lim = ((-75, -80, 0), (125, 80, 175))
    lim_exp = ((-75, -80, 0), (125, 80, 300))
    montados = set()
    imagens = []
    for k, p in enumerate(PASSOS, 1):
        if p.get('explodir'):
            sel = [(n, it) for n, it in todos if not n.startswith(CAMERA + CABOS)]
            novos, velhos = [], []
            for n, (sol, cor) in sel:
                dz = 70.0 if n.startswith(SUBIR2) else 140.0 if n.startswith(SUBIR3) else 0.0
                s2 = sol.moved(cq.Location(cq.Vector(0, 0, dz))) if dz else sol
                (novos if dz else velhos).append((s2, cor))
            tri_n, tri_v, L = render.triangulos(novos), render.triangulos(velhos), lim_exp
            montados |= {n for n, _ in todos if n.startswith(SUBIR2)}
        else:
            so = p.get('so')
            if so:                                  # sub-montagem fora do carro
                novos = [it for n, it in todos if n.startswith(so)]
                velhos = []
            else:
                novos = [it for n, it in todos if n.startswith(p['novos']) and n not in montados]
                velhos = [it for n, it in todos if n in montados]
                montados |= {n for n, _ in todos if n.startswith(p['novos'])}
            if p.get('tudo'):
                novos, velhos = novos + velhos, []
            tri_n, tri_v, L = render.triangulos(novos), render.triangulos(velhos), lim
        arq = os.path.join(SAIDA, 'passo_%02d.png' % k)
        desenhar(tri_n, tri_v, arq, p['ang'], L, p['t'])
        imagens.append(arq)
        print('passo', k, p['t'])
    # PDF A4 retrato: titulo, imagem, texto
    pdf = os.path.join(SAIDA, 'manual_montagem.pdf')
    with PdfPages(pdf) as doc:
        fig = plt.figure(figsize=(8.27, 11.69))
        fig.text(0.5, 0.80, 'Robocar Blitz', ha='center', fontsize=30, weight='bold')
        fig.text(0.5, 0.75, 'Manual de montagem do chassi v4', ha='center', fontsize=18)
        img = plt.imread(os.path.join(AQUI, '..', 'imagens', 'vista_3d.png'))
        ax = fig.add_axes([0.08, 0.25, 0.84, 0.45]); ax.imshow(img); ax.axis('off')
        ordem = '\n'.join('%2d. %s' % (k, p['t']) for k, p in enumerate(PASSOS, 1))
        fig.text(0.12, 0.05, 'Passos:\n' + ordem, fontsize=10, va='bottom', family='monospace')
        fig.text(0.60, 0.08, 'Pecas novas de cada passo em cor;\nas ja montadas, em cinza claro.\n\n'
                 'Medidas, cabos e parafusos:\nmecanica/chassi_v4/MONTAGEM.md', fontsize=9, color='0.3')
        doc.savefig(fig); plt.close(fig)
        for k, (p, arq) in enumerate(zip(PASSOS, imagens), 1):
            fig = plt.figure(figsize=(8.27, 11.69))
            fig.text(0.06, 0.95, '%d. %s' % (k, p['t']), fontsize=18, weight='bold')
            ax = fig.add_axes([0.04, 0.40, 0.92, 0.53]); ax.imshow(plt.imread(arq)); ax.axis('off')
            fig.text(0.06, 0.925, 'em cor: o que entra neste passo; em cinza: o que ja esta montado. Frente = lado da esfera/camera.',
                     fontsize=8.5, color='0.4')
            itens = []
            for l in p['txt']:                     # frase que continua na linha seguinte (comeca minuscula)
                if itens and (l[:1].islower() or l.startswith(('os ', 'pelos', 'do #', 'chave ON', 'colado'))):
                    itens[-1] += ' ' + l
                else:
                    itens.append(l)
            linhas = []
            for l in itens:
                w = textwrap.wrap(l, 92)
                linhas += ['- ' + w[0]] + ['  ' + x for x in w[1:]]
            fig.text(0.06, 0.37, '\n'.join(linhas), fontsize=10.5, va='top', linespacing=1.6)
            fig.text(0.94, 0.02, '%d / %d' % (k, len(PASSOS)), ha='right', fontsize=8, color='0.5')
            doc.savefig(fig); plt.close(fig)
    print(os.path.normpath(pdf))


if __name__ == '__main__':
    principal()
