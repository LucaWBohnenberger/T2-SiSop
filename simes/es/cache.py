# -*- coding: utf-8 -*-
"""
Módulo M1 — cache de blocos (buffer cache).

Referência: Silberschatz, 9ª ed., 13.4.3 (Caching) e 12.6 (Efficiency and Performance) — pesquisa.

Implementem CacheLRU e CacheFIFO com a interface abaixo. O simulador de E/S chama:

    ler(bloco) -> bool
        True se o bloco está na cache (acerto). Num acerto, a LRU atualiza a recência;
        a FIFO não muda nada.
    inserir(bloco) -> list[int]
        Chamado depois de uma falta de leitura, quando o bloco chega do disco. Se a cache
        estiver cheia, expulsa uma vítima (LRU: a usada há mais tempo; FIFO: a que entrou
        primeiro). Devolve os blocos SUJOS expulsos, que o simulador vai gravar no disco.
    escrever(bloco) -> list[int]
        Escrita do usuário. Coloca (ou atualiza) o bloco na cache e devolve a lista de blocos
        que precisam ser gravados no disco AGORA:
          write-through: o próprio bloco (+ sujos expulsos, que não existem nesta política);
          write-back:    só os blocos sujos expulsos; o bloco escrito fica marcado como sujo.
        Uma escrita conta como acesso para a LRU.
    sincronizar() -> list[int]
        Gravação periódica (a cada INTERVALO_SYNC_MS): devolve todos os blocos sujos e os
        marca como limpos.
    sujos() -> int
        Quantos blocos estão sujos agora (usado para medir a perda numa queda de energia).

Política de escrita: 'write-through' ou 'write-back'.
"""


from collections import OrderedDict


class Cache:
    """
    Implementação comum: um OrderedDict bloco -> sujo (bool). O primeiro item é sempre a
    próxima vítima. A LRU e a FIFO só diferem em `atualiza_recencia`: na LRU, todo acesso
    (leitura ou escrita) leva o bloco para o fim da ordem; na FIFO, a ordem é só a de entrada.
    """
    nome = "?"
    atualiza_recencia = False

    def __init__(self, capacidade, escrita="write-back"):
        if escrita not in ("write-through", "write-back"):
            raise ValueError("escrita deve ser 'write-through' ou 'write-back'")
        if capacidade < 1:
            raise ValueError("a capacidade deve ser de pelo menos 1 bloco")
        self.capacidade = capacidade
        self.escrita = escrita
        self.blocos = OrderedDict()
        self.n_sujos = 0

    def _tocar(self, bloco):
        if self.atualiza_recencia:
            self.blocos.move_to_end(bloco)

    def _abrir_espaco(self):
        """Expulsa vítimas até caber mais um bloco; devolve as sujas (a gravar no disco)."""
        gravar = []
        while len(self.blocos) >= self.capacidade:
            vitima, sujo = self.blocos.popitem(last=False)
            if sujo:
                self.n_sujos -= 1
                gravar.append(vitima)
        return gravar

    def ler(self, bloco):
        if bloco in self.blocos:
            self._tocar(bloco)
            return True
        return False

    def inserir(self, bloco):
        if bloco in self.blocos:          # outra falta já trouxe o bloco
            self._tocar(bloco)
            return []
        gravar = self._abrir_espaco()
        self.blocos[bloco] = False
        return gravar

    def escrever(self, bloco):
        if bloco in self.blocos:
            gravar = []
            self._tocar(bloco)
        else:
            gravar = self._abrir_espaco()
            self.blocos[bloco] = False
        if self.escrita == "write-through":
            return gravar + [bloco]       # o bloco fica limpo: já vai para o disco
        if not self.blocos[bloco]:
            self.blocos[bloco] = True
            self.n_sujos += 1
        return gravar

    def sincronizar(self):
        gravar = [b for b, sujo in self.blocos.items() if sujo]
        for b in gravar:
            self.blocos[b] = False
        self.n_sujos = 0
        return gravar

    def sujos(self):
        return self.n_sujos


class CacheLRU(Cache):
    """Least Recently Used: expulsa o bloco acessado há mais tempo."""
    nome = "LRU"
    atualiza_recencia = True


class CacheFIFO(Cache):
    """First-In, First-Out: expulsa o bloco que entrou primeiro, mesmo que muito usado."""
    nome = "FIFO"
    atualiza_recencia = False


CACHES = {"LRU": CacheLRU, "FIFO": CacheFIFO}


def criar_cache(nome, capacidade, escrita):
    try:
        return CACHES[nome](capacidade, escrita)
    except KeyError:
        raise ValueError("cache desconhecida: %s" % nome)
