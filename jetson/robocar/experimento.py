"""Testes controlados (D-108): sorteia a condicao de cada corrida e guarda onde parou. Logica pura + arquivos em dados/.

Uma bateria = uma corrida de cada condicao, em ordem sorteada (semente fixa na definicao). A agenda inteira e sorteada
na 1a vez e fica gravada; a tela nunca mostra a condicao. O robo fica sem cabo: o programa abre pelo SSH, a conexao cai
e cada largada e pelo botao. O que aconteceu em cada largada vai para eventos.jsonl (uma linha por evento), e a proxima
corrida e sempre o 1o item da agenda ainda sem resultado: desligar o robo ou trocar a bateria nao perde nada.

Definicao (config/experimentos/<nome>.json): {"semente", "blocos", "fim_cm", "fim_s", "cancelar_ate_cm",
  "base": ajustes comuns, "condicoes": {nome: ajustes}}. Ajustes = secoes do config.json. Python 3.6, sem dependencias.
"""

import csv
import hashlib
import json
import os
import random
import subprocess
import threading
import time

from robocar import configuracao

PASTA_DEFINICOES = os.path.join(os.path.dirname(configuracao.ARQ_CONFIG), "experimentos")
PASTA_RESULTADOS = os.path.join(configuracao.PASTA_DADOS, "experimentos")

FEITA = "feita"                 # conta (inclusive quando o robo erra): nunca se repete
CANCELADA = "cancelada"         # botao antes de cancelar_ate_cm: a mesma condicao volta na proxima largada
INTERROMPIDA = "interrompida"   # a energia ou a ESP32 caiu, ou o robo nao saiu do lugar: tambem repete

TRAVADO = "nao saiu do lugar (roda travada ou fio solto?)"
TRAVADO_S = 4.0                 # sem passar de cancelar_ate_cm nesse tempo = defeito, nao a condicao (D-110)
PROCURA_MAX_CM = 150.0          # quanto da procura pela linha se desconta do fim_cm (D-109)


# valem para todas as condicoes: o laco principal le uma vez, e mudar a visao trocaria a calibracao feita na largada
FIXOS = {"zona_morta", "trim", "pulsos_por_cm", "margem_centro"}


class ErroExperimento(ValueError):
    pass


def _somar_ajustes(a, b):
    r = {s: dict(v) for s, v in a.items()}
    for s, v in b.items():
        r.setdefault(s, {}).update(v)
    return r


def carregar_definicao(nome, pasta=None):
    caminho = os.path.join(pasta or PASTA_DEFINICOES, nome + ".json")
    if not os.path.exists(caminho):
        existem = sorted(f[:-5] for f in os.listdir(pasta or PASTA_DEFINICOES) if f.endswith(".json"))
        raise ErroExperimento("experimento '%s' nao existe. Ha: %s" % (nome, ", ".join(existem)))
    with open(caminho, "r") as f:
        d = json.load(f)
    for chave in ("semente", "blocos", "fim_cm", "fim_s", "cancelar_ate_cm", "base", "condicoes"):
        if chave not in d:
            raise ErroExperimento("%s: falta '%s'" % (caminho, chave))
    if not d["condicoes"] or int(d["blocos"]) < 1:
        raise ErroExperimento("%s: precisa de condicoes e de pelo menos 1 bloco" % caminho)
    for nome_c, aj in d["condicoes"].items():
        for secao, valores in aj.items():
            ruins = FIXOS & set(valores) if secao == "controle" else set()
            if secao not in ("controle", "experimento") or ruins:
                raise ErroExperimento("%s: a condicao '%s' nao pode mudar %s" % (
                    caminho, nome_c, ", ".join(sorted(ruins)) or "a secao " + secao))
    return d


def versao_do_codigo(repo):
    """'<commit>' ou '<commit>-alterado' (arquivos mudados sem commit); '?' sem git."""
    try:
        h = subprocess.check_output(["git", "-C", repo, "rev-parse", "--short=7", "HEAD"]).decode().strip()
        sujo = subprocess.check_output(["git", "-C", repo, "status", "--porcelain", "-uno", "--", "jetson"]).strip()
        return h + ("-alterado" if sujo else "")
    except (OSError, subprocess.CalledProcessError):
        return "?"


def sortear_agenda(condicoes, blocos, semente):
    """[(bloco, condicao), ...]: cada bloco tem cada condicao uma vez, em ordem embaralhada."""
    rng = random.Random(semente)
    agenda = []
    for b in range(1, int(blocos) + 1):
        ordem = sorted(condicoes)
        rng.shuffle(ordem)
        agenda += [(b, c) for c in ordem]
    return agenda


def _resumo(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode("utf-8")).hexdigest()[:16]


class Experimento(object):

    def __init__(self, nome, arq_config=None, pasta=None, pasta_definicoes=None, ajustes=None, versao=""):
        self.nome = nome
        self.d = carregar_definicao(nome, pasta_definicoes)
        self.pasta = os.path.join(pasta or PASTA_RESULTADOS, nome)
        if not os.path.isdir(self.pasta):
            os.makedirs(self.pasta)
        self.versao = versao
        self.cfgs = {}
        for c, aj in self.d["condicoes"].items():
            junto = _somar_ajustes(_somar_ajustes(ajustes or {}, self.d["base"]), aj)
            self.cfgs[c] = configuracao.carregar_config(arq_config, junto)
        self.assinatura = self._assinar()
        self.eventos = self._ler_eventos()
        novo = self.largadas() == 0         # ate a 1a largada da para ajustar; depois, congelado
        self._conferir_congelado(novo)
        self.agenda = self._ler_ou_sortear_agenda(novo)
        self.atual = None           # evento da largada em andamento
        self.t0 = None
        self.dist_ant, self.procura_cm = None, 0.0

    # ---------------------------------------------------------------- definicao congelada e agenda
    def _assinar(self):
        """Resumo do que muda o comportamento: definicao + config efetivo de cada condicao (sem porta nem tela)."""
        efetivos = {c: {s: v for s, v in cfg.items() if s not in ("exibicao",)} for c, cfg in self.cfgs.items()}
        for cfg in efetivos.values():
            cfg["esp32"] = {k: v for k, v in cfg["esp32"].items() if k != "porta"}
        return _resumo({"definicao": self.d, "configs": efetivos})

    def _conferir_congelado(self, novo):
        arq = os.path.join(self.pasta, "congelado.json")
        if not novo and os.path.exists(arq):
            with open(arq, "r") as f:
                antes = json.load(f)
            if antes["assinatura"] != self.assinatura:
                raise ErroExperimento(
                    "os parametros de '%s' mudaram depois da 1a corrida (assinatura %s, agora %s). Volte ao commit %s "
                    "ou crie outro experimento com outro nome: nao da para misturar no mesmo resultado."
                    % (self.nome, antes["assinatura"], self.assinatura, antes.get("versao") or "?"))
            if self.versao and antes.get("versao") != self.versao:
                print("AVISO: o codigo mudou desde a 1a corrida deste teste (%s, agora %s)." % (
                    antes.get("versao"), self.versao))
            return
        with open(arq, "w") as f:
            json.dump({"assinatura": self.assinatura, "versao": self.versao, "definicao": self.d,
                       "configs": self.cfgs}, f, indent=1, sort_keys=True)

    def _ler_ou_sortear_agenda(self, novo):
        arq = os.path.join(self.pasta, "agenda.csv")
        if novo or not os.path.exists(arq):
            agenda = sortear_agenda(self.d["condicoes"], self.d["blocos"], self.d["semente"])
            with open(arq + ".tmp", "w") as f:
                f.write("item,bateria,condicao\n")
                for i, (b, c) in enumerate(agenda, 1):
                    f.write("%d,%d,%s\n" % (i, b, c))
            os.rename(arq + ".tmp", arq)
        with open(arq, "r") as f:
            return [(int(x["bateria"]), x["condicao"]) for x in csv.DictReader(f)]

    def _ler_eventos(self):
        arq = os.path.join(self.pasta, "eventos.jsonl")
        evs = []
        if os.path.exists(arq):
            with open(arq, "r") as f:
                for linha in f:
                    try:
                        evs.append(json.loads(linha))
                    except ValueError:
                        pass            # ultima linha cortada pela falta de energia
        return evs

    def _gravar(self, ev, esperar):
        with open(os.path.join(self.pasta, "eventos.jsonl"), "a") as f:
            f.write(json.dumps(ev, sort_keys=True) + "\n")
            f.flush()
            fd = os.dup(f.fileno())

        def sincronizar():
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        if esperar:
            sincronizar()
        else:                           # na largada o fsync do microSD nao pode segurar o laco de controle
            th = threading.Thread(target=sincronizar)
            th.daemon = True
            th.start()
        self.eventos.append(ev)

    # ---------------------------------------------------------------- andamento
    def feitas(self):
        return {e["item"] for e in self.eventos if e["ev"] == "fim" and e["status"] == FEITA}

    def largadas(self):
        """Vezes que o botao largou o robo (inclui canceladas): e o numero falado no video."""
        return sum(1 for e in self.eventos if e["ev"] == "largada")

    def proxima(self):
        """{"largada", "item", "bateria", "condicao"} da proxima corrida, ou None se acabou."""
        feitas = self.feitas()
        for i, (b, c) in enumerate(self.agenda, 1):
            if i not in feitas:
                return {"largada": self.largadas() + 1, "item": i, "bateria": b, "condicao": c}
        return None

    def config_da_proxima(self):
        p = self.proxima()
        return self.cfgs[p["condicao"]] if p else None

    def largar(self, t, **extras):
        p = self.proxima()
        if p is None:
            return None
        self.atual = dict(p, ev="largada", t=t, hora=time.strftime("%Y-%m-%d %H:%M:%S"), **extras)
        self.t0 = t
        self.dist_ant, self.procura_cm = None, 0.0
        self._gravar(self.atual, esperar=False)
        return self.atual

    def deve_parar(self, t, dist_cm, procurando=False):
        """Motivo para encerrar a corrida em andamento, ou None.

        fim_cm nao conta o que a roda andou procurando a linha (D-109): no ensaio, 58 e 84 cm de vaivem depois do U
        fizeram o robo parar antes do portao de saida.
        """
        if self.atual is None:
            return None
        if dist_cm is not None:
            if procurando and self.dist_ant is not None:
                self.procura_cm += max(0.0, dist_cm - self.dist_ant)
            self.dist_ant = dist_cm
            if dist_cm - min(self.procura_cm, PROCURA_MAX_CM) >= self.d["fim_cm"]:
                return "fim do trecho"
        if t - self.t0 >= self.d["fim_s"]:
            return "tempo"
        if dist_cm is not None and t - self.t0 >= TRAVADO_S and dist_cm < self.d["cancelar_ate_cm"]:
            return TRAVADO
        return None

    def encerrar(self, t, motivo, dist_cm, botao=False, falha=False):
        """botao: a equipe parou o robo andando. falha: a ESP32 desarmou sozinha. Devolve o status."""
        if self.atual is None:
            return None
        status = FEITA
        if falha or motivo == TRAVADO:
            status = INTERROMPIDA
        elif botao and (dist_cm or 0.0) < self.d["cancelar_ate_cm"]:
            status = CANCELADA
        ev = {k: self.atual[k] for k in ("largada", "item", "bateria", "condicao")}
        ev.update(ev="fim", t=t, duracao_s=round(t - self.t0, 3), motivo=motivo, status=status,
                  dist_cm=None if dist_cm is None else round(dist_cm, 1), procura_cm=round(self.procura_cm, 1))
        self.atual = None
        self._gravar(ev, esperar=True)
        return status

    def andamento(self):
        n, k = len(self.agenda), len(self.d["condicoes"])
        f = len(self.feitas())
        p = self.proxima()
        if p is None:
            return "ACABOU: %d de %d corridas feitas (%d largadas)." % (f, n, self.largadas())
        return "%d de %d corridas feitas. Proxima: LARGADA %d (bateria %d de %d, corrida %d de %d)." % (
            f, n, p["largada"], p["bateria"], len(self.agenda) // k, (p["item"] - 1) % k + 1, k)


def tabela_corridas(eventos):
    """Junta largada + fim de cada corrida. Sem 'fim' = a energia caiu no meio (interrompida)."""
    fins = {e["largada"]: e for e in eventos if e["ev"] == "fim"}
    linhas = []
    for e in eventos:
        if e["ev"] != "largada":
            continue
        f = fins.get(e["largada"], {"status": INTERROMPIDA, "motivo": "sem fim no registro"})
        linhas.append(dict(e, status=f["status"], motivo=f.get("motivo"), duracao_s=f.get("duracao_s"),
                           dist_cm=f.get("dist_cm")))
    return linhas


def tempo_no_trecho(caminho_csv, de_cm, ate_cm):
    """Segundos entre passar de 'de_cm' e de 'ate_cm' (distancia da largada, no log). None = nao passou ou sem log."""
    t1 = None
    try:
        with open(caminho_csv, "r") as f:
            for linha in csv.DictReader(f):
                try:
                    t, d = float(linha["t"]), float(linha["dist_pista"])
                except (KeyError, TypeError, ValueError):       # linha cortada ou ainda sem distancia
                    continue
                if t1 is None and d >= de_cm:
                    t1 = t
                if d >= ate_cm:
                    return t - t1
    except IOError:
        pass
    return None


class Cadenciador(object):
    """Imita a Jetson lenta (19-28 ms por quadro em vez de 8, D-088): segura cada quadro, depois da visao e antes do
    comando, ate a hora certa. Aumenta o intervalo e o atraso juntos, como a lentidao de verdade."""

    def __init__(self, hz):
        self.periodo = 1.0 / hz if hz and hz > 0 else 0.0
        self.alvo = None

    def espera(self, agora):
        if self.periodo <= 0:
            return 0.0
        if self.alvo is None or agora > self.alvo + self.periodo:
            self.alvo = agora
        e = max(0.0, self.alvo - agora)
        self.alvo += self.periodo
        return e
