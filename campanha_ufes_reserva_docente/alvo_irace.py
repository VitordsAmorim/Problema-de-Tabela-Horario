"""Target privado. Apenas custo e tempo são escritos na saída padrão lida pelo R."""
import re
import sys
import time
from pathlib import Path

from comum import METODOS, PLANO, SAIDA, TEMP, TOY, ambiente, ler

if __name__ == "__main__":
    ambiente()
    from execucoes import busca
    from selecao import parametros

    pasta, rodada, id_, nome, seed, *campos = sys.argv[1:]
    pasta, rodada, seed = Path(pasta).resolve(), Path(rodada).resolve(), int(seed)
    metodo = pasta.name
    base = pasta.parent.parent
    diagnostico = base.parent == TEMP and base.name.startswith("diagnostico_")
    if diagnostico and re.fullmatch(r"toy_UFES_[1-6]", nome):
        nome = TOY
    permitidos = [TOY] if diagnostico else PLANO["treino"]
    limite = 6 if diagnostico else PLANO["tempo_racing_s"]
    if (metodo not in METODOS or (base != SAIDA and not diagnostico)
            or pasta != base / "racing" / metodo or rodada.parent != pasta
            or rodada.name not in {"r01", "r02"} or nome not in permitidos
            or not re.fullmatch(r"[0-9]+_[0-9]+_[0-9]+", id_)):
        raise ValueError("Target, pasta ou instância fora do cenário.")
    if not diagnostico:
        fase = ler(base / "estado.json")["etapas"][metodo]
        if fase["situacao"] != "em execução" or time.time() >= fase["prazo"]:
            raise TimeoutError("Rodada fora do prazo da etapa.")
    planejadas = [1946280001, *PLANO["seeds_selecao"], *PLANO["seeds_confirmacao"], *PLANO["seeds_finais"]]
    if seed in planejadas:
        raise ValueError("Colisão entre semente sorteada pelo irace e uma semente de avaliação.")
    cfg = parametros(metodo, dict(zip(campos[::2], campos[1::2], strict=True)))
    obs = busca(base, rodada / "avaliacoes" / id_, metodo, nome, seed, cfg,
                limite, "diagnostico_irace" if diagnostico else "irace", id_)
    print(obs["fo"] if obs["factivel"] else 10**12)
    print(obs["tempo"])
