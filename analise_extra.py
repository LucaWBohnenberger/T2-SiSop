# -*- coding: utf-8 -*-
"""
Medições extras (fora de experimentos.py) usadas na análise do relatório.

Não alteram os resultados oficiais: usam as mesmas cargas e parâmetros e gravam só
resultados/analise_extra.txt.

    python3 analise_extra.py

1. Características das cargas de E/S (intervalo médio entre chegadas, processos, leituras).
2. X1: utilização do disco e tempo médio de serviço por escalonador (mostra a saturação).
3. X6: taxa de acerto máxima possível na carga reuso (só faltas compulsórias).
4. X6: tamanho de cada sincronização periódica do write-back e o tempo de resposta das
   leituras que chegam até 600 ms depois de uma sincronização, comparado ao resto.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from simes import parametros as P
from simes.cargas import ler_carga_es
from simes.disco import DiscoHDD
from simes.es.cache import criar_cache
from simes.es.escalonadores import criar_escalonador
from simes.es.simulador import simular_es
from simes.metricas import media

JANELA_MS = 600.0


def carga(nome):
    return ler_carga_es(os.path.join(AQUI, "cargas", "es_%s.txt" % nome))


def main():
    saida = []
    out = saida.append

    out("== 1. Cargas de E/S")
    for nome in ("sequencial", "aleatoria", "concentrada", "rajadas", "reuso"):
        r = carga(nome)
        ts = [x.chegada for x in r]
        out("%-11s n=%d intervalo_medio=%.2f ms blocos/req=%s processos=%d leituras=%.0f%%" % (
            nome, len(r), (ts[-1] - ts[0]) / (len(r) - 1), sorted(set(x.n_blocos for x in r)),
            len(set(x.processo for x in r)), 100.0 * sum(x.tipo == "L" for x in r) / len(r)))

    out("\n== 2. X1: utilização do disco e tempo médio de serviço")
    for nome in ("sequencial", "aleatoria", "concentrada", "rajadas"):
        reqs = carga(nome)
        for esc in ("FCFS", "SSTF", "SCAN"):
            res = simular_es(reqs, criar_escalonador(esc), DiscoHDD())
            servicos = [x.fim - x.inicio for x in res["concluidas"]]
            out("%-11s %-5s utilizacao=%.0f%% servico_medio=%.2f ms" % (
                nome, esc, 100.0 * sum(servicos) / res["tempo_total_ms"], media(servicos)))

    reqs = carga("reuso")
    vistos, compulsorias, leituras = set(), 0, 0
    for x in sorted(reqs, key=lambda q: (q.chegada, q.id)):
        if x.tipo == "L":
            leituras += 1
            compulsorias += x.bloco not in vistos
        vistos.add(x.bloco)
    out("\n== 3. X6: acerto máximo na carga reuso")
    out("leituras=%d faltas_compulsorias=%d acerto_maximo=%.2f%%" % (
        leituras, compulsorias, 100.0 * (leituras - compulsorias) / leituras))

    out("\n== 4. X6: sincronização periódica (a cada %.0f ms) e leituras próximas dela" % P.INTERVALO_SYNC_MS)
    for politica in ("LRU", "FIFO"):
        for cap in (64, 128, 256, 512, 1024):
            for escrita in ("write-through", "write-back"):
                cache = criar_cache(politica, cap, escrita)
                tamanhos = []
                original = cache.sincronizar

                def sincronizar(original=original, tamanhos=tamanhos):
                    blocos = original()
                    tamanhos.append(len(blocos))
                    return blocos

                cache.sincronizar = sincronizar
                res = simular_es(reqs, criar_escalonador("FCFS"), DiscoHDD(), cache=cache)
                leit = [x for x in res["concluidas"] if x.tipo == "L"]
                perto = [x.resposta for x in leit
                         if x.chegada > P.INTERVALO_SYNC_MS and x.chegada % P.INTERVALO_SYNC_MS < JANELA_MS]
                longe = [x.resposta for x in leit if x.chegada % P.INTERVALO_SYNC_MS >= JANELA_MS]
                out("%-4s %4d %-13s blocos_por_sync=%-20s leitura_ate_%dms_apos_sync=%.1f ms demais=%.1f ms" % (
                    politica, cap, escrita, tamanhos or "-", JANELA_MS, media(perto), media(longe)))

    texto = "\n".join(saida) + "\n"
    print(texto)
    os.makedirs(os.path.join(AQUI, "resultados"), exist_ok=True)
    with open(os.path.join(AQUI, "resultados", "analise_extra.txt"), "w", encoding="utf-8") as f:
        f.write(texto)


if __name__ == "__main__":
    main()
