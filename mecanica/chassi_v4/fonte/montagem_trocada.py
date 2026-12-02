"""Montagem com os andares trocados (D-043): ESP32 no andar 2, Jetson no andar 3, com as chapas COMO FORAM CORTADAS.

Nao muda o corte: pega o modelo normal e move as pecas compradas.
  * Jetson: do andar 2 para o 3, portas para tras (borda das portas 1 mm dentro da borda de tras do andar 3).
  * placa da ESP32: do andar 3 para o 2, GIRADA 180 graus (conectores dos motores para tras, perto dos furos por onde
    sobem os cabos dos motores; USB-C e VM para a frente), no lugar da Jetson, sobre 2 porcas M3 (~5 mm).
  * botao de largada (push button 12 mm): andar 3, na frente, ao lado do mastro (furo novo, a mao).
Confere interferencia de tudo (chapas, pecas, camera, luz) e grava ../chassi_montado_esp_no_andar2.step + imagens.
Os cabos nao entram (as rotas mudaram).
  python3 montagem_trocada.py
"""
import os, sys
import numpy as np
import cadquery as cq
import modelo, render
import verificacoes as V
import modelos_reais
from geometria import cilindro

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, '..')
BTN_Y = float(sys.argv[1]) if len(sys.argv) > 1 else -42.0
BTN_X = float(sys.argv[2]) if len(sys.argv) > 2 else 64.0


def mover(sol, dx=0.0, dz=0.0, girar_em=None):
    if girar_em is not None:
        sol = sol.rotate(cq.Vector(girar_em, 0, 0), cq.Vector(girar_em, 0, 1), 180)
    return sol.moved(cq.Location(cq.Vector(dx, 0, dz)))


def montar(m):
    ch = {n: s for n, s, _ in modelo.chapas_3d(m)}
    a3 = V.bbox(ch['andar3']); a2 = V.bbox(ch['andar2'])
    ZA2t, ZA3t = a2[1][2], a3[1][2]
    jet = [p for p in m.compradas if p['grupo'] == 'jetson']
    esp = [p for p in m.compradas if p['grupo'] == 'placa_esp32']
    j0 = min(V.bbox(p['solido'])[0][0] for p in jet if p['nome'] == 'jetson_placa')
    dxj = (a3[0][0] + 1.0) - j0                       # borda das portas 1 mm dentro da borda de tras do andar 3
    dzj = ZA3t - ZA2t
    eb = V.bbox(next(p['solido'] for p in esp if p['nome'] == 'placa_esp32'))
    cx_esp = (eb[0][0] + eb[1][0]) / 2
    L = eb[1][0] - eb[0][0]
    novo_cx = 0.0 + L / 2                             # ocupa x 0..73, onde estava a Jetson
    dz_esp = (ZA2t + 4.8) - eb[0][2]                  # 2 porcas M3 empilhadas
    pecas = []
    for n, s in ch.items():
        pecas.append(dict(nome=n, solido=s, tipo='chapa', grupo=n, cor=render.COR_MDF[:3]))
    reais, tira = modelos_reais.pecas(m)
    for p in m.compradas:
        if p['grupo'] == 'botao_desligar':
            continue
        if p['nome'] in tira:
            continue
        s = p['solido']
        if p['grupo'] == 'jetson':
            s = mover(s, dxj, dzj)
        elif p['grupo'] == 'placa_esp32':
            s = mover(s, novo_cx - cx_esp, dz_esp, girar_em=cx_esp)
        pecas.append(dict(nome=p['nome'], solido=s, tipo=p['cat'], grupo=p['grupo'], cor=p['cor']))
    for nome, s, cor in reais:
        grupo = 'placa_esp32' if 'esp32' in nome else nome
        if 'esp32' in nome:
            s = mover(s, novo_cx - cx_esp, dz_esp, girar_em=cx_esp)
        if 'distribuicao' in nome:
            grupo = 'placa_fusivel'
        if 'motor_n20' in nome:
            grupo = 'motor_' + nome[-3:]
        if nome.startswith('roda'):
            grupo = 'motor_' + nome[-3:]
        pecas.append(dict(nome=nome, solido=s, tipo='real', grupo=grupo, cor=cor))
    for p in modelo.camera_compradas(m, m.P['CAM_ANG_NOMINAL']):
        pecas.append(dict(nome=p['nome'], solido=p['solido'], tipo='camera', grupo='camera', cor=p['cor']))
    # botao de largada: push button 12 mm (cabeca 18 mm, 9 de altura; corpo + terminais 22 mm embaixo; porca 18 mm)
    b = (BTN_X, BTN_Y)
    pecas.append(dict(nome='botao_largada', solido=cilindro((*b, ZA3t - 3 - 22), (*b, ZA3t - 3), 13.0), tipo='botao', grupo='botao',
                      cor=(0.1, 0.1, 0.1)))
    pecas.append(dict(nome='botao_largada_cabeca', solido=cilindro((*b, ZA3t), (*b, ZA3t + 9), 18.0), tipo='botao', grupo='botao',
                      cor=(0.85, 0.85, 0.85)))
    pecas.append(dict(nome='botao_largada_porca', solido=cilindro((*b, ZA3t - 6), (*b, ZA3t - 3), 18.0), tipo='botao', grupo='botao',
                      cor=(0.6, 0.6, 0.6)))
    pecas.append(dict(nome='dedo_botao', solido=cilindro((*b, ZA3t + 9), (*b, ZA3t + 60), 14.0), tipo='acesso', grupo='dedo',
                      cor=(1, 0, 0)))
    info = dict(dxj=dxj, dzj=dzj, esp_x=(0.0, L), btn=b, ZA2t=ZA2t, ZA3t=ZA3t)
    return pecas, info


def conferir(pecas):
    lista = []
    for p in pecas:
        d = dict(nome=p['nome'], solido=p['solido'], tipo=p['tipo'], grupo=p['grupo'], ignora=set())
        d['bb'] = V.bbox(p['solido'])
        lista.append(d)
    # a placa da ESP32 do KiCad e as caixas antigas dela sao o mesmo objeto: mesmo grupo; idem distribuicao
    for d in lista:
        if d['tipo'] == 'acesso':
            d['ignora'] = {'botao'}
    # o botao atravessa o andar 3 (furo de 12 mm a mao) e a porca encosta nele
    for d in lista:
        if d['grupo'] == 'botao':
            d['ignora'] = {'andar3'}
    return V.interferencias(lista)


def principal():
    m = modelo.construir()
    pecas, info = montar(m)
    ach = conferir(montar(modelo.construir(m.P, verif=True))[0])   # rasgo = espessura, como na verificacao normal
    print('Jetson: dx %.1f dz %.1f | ESP32 x %.0f..%.0f | botao em (%.0f ; %.0f) mm' % (
        info['dxj'], info['dzj'], *info['esp_x'], *info['btn']))
    if ach:
        print('INTERFERENCIAS:')
        for a, b, vol in ach:
            print('  %s x %s: %.1f mm3' % (a, b, vol))
    else:
        print('nenhuma interferencia (chapas como cortadas, pecas, camera, luz, dedo no botao)')
    tudo = [p for p in pecas if p['tipo'] != 'acesso']
    lo = np.min([V.bbox(p['solido'])[0] for p in tudo], axis=0); hi = np.max([V.bbox(p['solido'])[1] for p in tudo], axis=0)
    print('tamanho: %.0f x %.0f x %.0f mm' % tuple(hi - lo))
    asm = cq.Assembly(name='robocar_blitz_v4_esp_no_andar2')
    for p in tudo:
        asm.add(cq.Workplane().add(p['solido']), name=p['nome'], color=cq.Color(*p['cor']))
    arq = os.path.join(OUT, 'chassi_montado_esp_no_andar2.step')
    asm.save(arq)
    tri = render.triangulos([(p['solido'], tuple(p['cor']) + (1.0,)) for p in tudo])
    lim = ((-75, -80, 0), (125, 80, 175))
    os.makedirs(os.path.join(OUT, 'imagens'), exist_ok=True)
    render.vista3d(tri, os.path.join(OUT, 'imagens', 'esp_no_andar2_3d.png'), 24, -52,
                   'ESP32 no andar 2, Jetson no andar 3 (D-043) - luz da camera no topo do mastro', lim)
    render.vista3d(tri, os.path.join(OUT, 'imagens', 'esp_no_andar2_tras.png'), 26, 128,
                   'Tras: portas da Jetson (andar 3), placa de distribuicao e chave', lim)
    print(os.path.normpath(arq))
    return 1 if ach else 0


if __name__ == '__main__':
    sys.exit(principal())
