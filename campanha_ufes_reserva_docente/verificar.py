"""Diagnóstico independente. Escreve somente em .tmp desta pasta."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


from comum import (METODOS, PLANO, RAIZ, REFERENCIAS, TEMP, TOY, ambiente, codigo, hash_arq)


def verificar_regra(pasta):
    from timetable.problems.ufes.contexto import montar_contexto
    from timetable.problems.ufes.domain.slots import Periodo
    from timetable.problems.ufes.solution.operacoes import alocar, desalocar
    from timetable.problems.ufes.solution.solucao import Alocacao, Solucao
    from timetable.solver.cplex.ufes import busca, highs
    from timetable.solver.cplex.ufes.modelo import construir

    texto = (RAIZ / "data/instances/ufes/toy_UFES.ctt").read_text(encoding="utf-8")
    entrada = pasta / "didatica.txt"
    entrada.write_text("""Nome: Didatica
Disciplinas: 3
Salas: 3
Labs: 0
Dias: 1
Horarios_por_dia: 4
Turnos: 1
Curriculos: 3
Aulas_Fixas: 0
Indisponibilidades: 0
Pesos: 15

CURSOS:
A 2 Ana Bia 1 1 10 S
C 1 Bia 2 1 10 S
D 2 Davi Bia 1 1 10 S

SALAS:
s1 20
s2 20
s3 20

LABS:

TURNOS:
Mat 0 3

CURRICULA:
ca 1 Mat 1 A 0
cc 1 Mat 1 C 0
cd 1 Mat 1 D 0

AULAS_FIXAS:

INDISPONIBILIDADES:

PESOS:
""" + texto.split("\nPESOS:\n")[1], encoding="utf-8")
    ctx = montar_contexto(entrada)
    aulas = {a.id_aula: a for a in ctx.aulas}
    a, c, c2, d = (aulas[n] for n in ("A#1", "C#1", "C#2", "D#1"))
    salas = {v.recurso.codigo: v.recurso for v in ctx.doms[a.id_aula]}
    p = Periodo(0, 1)
    s = Solucao()
    alocar(s, ctx.problema, a, p, salas["s1"], "Ana")
    for outra, titular in ((c, "Bia"), (d, "Davi")):
        antes = s.ocupado_professor.copy()
        try:
            alocar(s, ctx.problema, outra, p, salas["s2"], titular)
        except ValueError:
            pass
        else:
            raise AssertionError("Conflito de reserva passou na inserção.")
        assert antes == s.ocupado_professor and len(s.alocacoes) == 1
        grade = Solucao(alocacoes={**s.alocacoes, outra.id_aula: Alocacao(p, salas["s2"], titular)})
        assert any("Bia" in msg for msg in ctx.avaliador.checar_hard(grade)[1])
    desalocar(s, ctx.problema, a)
    assert not s.ocupado_professor
    try:
        alocar(s, ctx.problema, a, p, salas["s1"], "Bia")
    except ValueError:
        pass
    else:
        raise AssertionError("Segundo nome foi aceito como titular.")
    for aula, h, sala in [(a, 1, "s1"), (c, 0, "s2"), (c2, 2, "s2"), (d, 3, "s3")]:
        alocar(s, ctx.problema, aula, Periodo(0, h), salas[sala], aula.professores[0])
    av = ctx.avaliador.avaliar(s)
    assert av.hard_ok and av.soft_penalidades["janelas_professor"] == 1
    modelo = construir(ctx)
    try:
        # Obriga a mesma grade manual no MILP e compara cada componente no extrator canônico.
        for aid, op in s.alocacoes.items():
            j = modelo.candidatos[aid].index((op.periodo, op.recurso, op.professor))
            modelo.modelo.add_constraint(modelo.variaveis[aid, j] == 1)
        sol = modelo.modelo.solve()
        assert sol is not None and modelo.extrair(sol)[1].soft_custos == av.soft_custos
    finally:
        modelo.modelo.end()
    for outra in (c, d):
        modelo = construir(ctx)
        try:
            for aula, sala in ((a, "s1"), (outra, "s2")):
                j = modelo.candidatos[aula.id_aula].index((p, salas[sala], aula.professores[0]))
                modelo.modelo.add_constraint(modelo.variaveis[aula.id_aula, j] == 1)
            assert modelo.modelo.solve() is None, "O MILP permitiu conflito docente."
        finally:
            modelo.modelo.end()
    for motor in (busca, highs):
        res = motor.buscar(ctx, parametros=busca.ParametrosCPLEX(tempo_max_s=10))
        assert res["status"] == "otimo_comprovado" and res["avaliacao"].hard_ok
    print("Reserva contra titular e reserva, titularidade, desalocação, FO e MILP verificados.")


def verificar_selecao():
    from selecao import escolher, decidir_tempo, postos
    from relatorio import wilcoxon
    seeds = PLANO["seeds_confirmacao"]
    cfg = {m: {"a": {}, "b": {}} for m in METODOS}
    blocos = {}
    for m in METODOS:
        blocos[m] = [{"instancia": n, "seed": s, "id": i,
                      "eventos": [(10., f, 1), (600., f - 10, 2), (900., f - 11, 3)]}
                     for n in PLANO["treino"] for s in seeds for i, f in [("a", 100), ("b", 200)]]
    assert decidir_tempo(blocos, cfg)["tempo_s"] == 720
    for r in blocos["brkga"]:
        r["eventos"] = [(800., 100 if r["id"] == "a" else 200, 1)]
    assert decidir_tempo(blocos, cfg)["tempo_s"] == 960
    ranking = postos(blocos["brkga"], cfg["brkga"], seeds, 480)
    try:
        escolher(ranking, 1, 30)
    except ValueError:
        pass
    else:
        raise AssertionError("Configuração sem cobertura foi selecionada.")
    assert wilcoxon([1, 2, 3, 4, 5]) == 0.0625 and wilcoxon([0, 0, 0]) == 1
    print("Seleção pareada, marcos temporais, cobertura e estatística verificados.")


def main():
    ambiente()
    codigo()
    from execucoes import busca, conferir_grade, inicial, manual, milp
    from comum import gravar
    from timetable.experiments.registros import ler_registro
    from timetable.solver.brkga.compilar_api import DESTINO, compilar, conferir_binario

    TEMP.mkdir(exist_ok=True)
    if not (DESTINO / "compilacao.json").exists():
        compilar()
    conferir_binario()
    for n, aulas, fo in [("ALG_20232", 94, 12835), ("ALG_20241", 79, 9175)]:
        r = manual(n)
        assert r["situacao"] == "factível" and (r["aulas"], r["fo"]) == (aulas, fo)
        print(n, aulas, fo)
    verificar_selecao()
    with tempfile.TemporaryDirectory(dir=TEMP, prefix="diagnostico_") as tmp:
        base = Path(tmp)
        verificar_regra(base)
        inicial(base, TOY)
        finais, milps = [], []
        for metodo in METODOS:
            args = (base, base / metodo, metodo, TOY, 33, REFERENCIAS[metodo]["parametros"],
                    6, "piloto", "controle")
            r = busca(*args)
            assert r["factivel"] and r["passos"] > 0
            if metodo == "brkga":
                assert r["pior_avaliacao_s"] > 0
            conferir_grade(ler_registro(RAIZ / r["registro"]), TOY)
            assert busca(*args) == r
            finais.append(r)
        if "--milp" in sys.argv or "--publicacao" in sys.argv:
            for solver in PLANO["solvers"]:
                linha = milp(base, TOY, solver, 8)
                milps.append(linha)
                assert linha["orcamento_completo"]
                print(solver, linha["status"], linha["fo"], linha["limite_inferior"])
        if "--irace" in sys.argv:
            from selecao import cenario
            for metodo in METODOS:
                cmd = cenario(base, metodo, 0)
                subprocess.run([*cmd, "--conferir-orcamento"], check=True)
                nomes = [f"{TOY}_{i}" for i in range(1, 7)]
                (Path(cmd[4]) / "treino.txt").write_text("\n".join(nomes) + "\n", encoding="utf-8")
                subprocess.run([*cmd, "--check"], check=True)
        if "--publicacao" in sys.argv:
            from relatorio import publicacao
            from zipfile import ZipFile
            from openpyxl import load_workbook
            from unittest.mock import patch

            # Uma semente Toy real. As entradas de configuração abaixo são fixtures da publicação.
            cfg = {"tempo_s": 6, "vencedores": {m: {"id": "controle", "parametros": {}}
                                               for m in METODOS}, "evidencias": {}}
            for m in METODOS:
                ranking = [{"id": "controle", "n": 1, "posto": 1.0}]
                gravar(base / "selecao" / m / "ranking.json", ranking)
                cfg["evidencias"][m] = {"6": {"ranking": ranking}}
                rodada = base / "racing" / m / "r01"
                gravar(rodada / "orcamento_irace.json", {"solicitadas": 1, "realizadas": 1})
                (rodada / "elites.csv").write_text("controle", encoding="utf-8")
            gravar(base / "congelamento.json", cfg)
            gravar(base / "estado.json", {"finalidade": "diagnóstico de publicação"})
            gravar(base / "finais.json", finais)
            gravar(base / "milp.json", milps)
            with patch.dict(PLANO, {"treino": [], "reservadas": [TOY], "seeds_finais": [33],
                                    "metadados_reservadas": {}, "seeds_irace": {m: [1] for m in METODOS}}):
                res = publicacao(base)
            assert hash_arq(base / res["arquivo"]) == res["sha256"]
            with ZipFile(base / res["arquivo"]) as zip_:
                assert zip_.testzip() is None and all("entrega/" + nome in zip_.namelist()
                    for nome in ["rascunho_pt.pdf", "dissertacao-vitor_amorim.pdf", "execucoes.csv"])
            livro = load_workbook(base / "entrega/resultados_ufes.xlsx", read_only=True)
            assert sum(1 for _ in livro["execucoes"].values) == 3
            livro.close()
            print("Publicação Toy verificada: Excel, CSV, dois PDFs e ZIP íntegro.")
        print("Toy concluída nos dois motores; leitura, reavaliação e retomada verificadas.")


if __name__ == "__main__":
    main()
