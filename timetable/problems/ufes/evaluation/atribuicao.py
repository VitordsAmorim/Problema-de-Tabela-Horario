"""Atribuição contábil de penalidades às aulas participantes.

Custos compartilhados são divididos igualmente entre as aulas participantes.
Não se trata de custo marginal nem de inferência causal. A soma reproduz a FO.
"""


def custos_por_aula(sol, aula_por_id, avaliacao, pesos):
    """Distribui contabilmente a FO pelas aulas envolvidas em cada penalidade."""
    custos = {i: 0.0 for i in sorted(sol.alocacoes) if i in aula_por_id}

    def distribuir(nome, penalidade, ids):
        """Reparte o custo ponderado igualmente entre participantes presentes na solução."""
        ids = sorted(set(ids) & custos.keys())
        if ids:
            parcela = float(pesos[nome]) * float(penalidade) / len(ids)
            for i in ids:
                custos[i] += parcela

    def participantes(*, curso=None, curriculo=None, professor=None, posicoes=None):
        """Filtra aulas por disciplina, currículo, professor ou posições envolvidos no evento."""
        return [
            i
            for i in custos
            if (curso is None or aula_por_id[i].codigo_curso == curso)
            and (curriculo is None or curriculo in aula_por_id[i].curriculos)
            and (professor is None or sol.alocacoes[i].professor == professor)
            and (
                posicoes is None
                or (sol.alocacoes[i].periodo.dia, sol.alocacoes[i].periodo.horario) in posicoes
            )
        ]

    detalhes = avaliacao.soft_detalhes
    for nome in ("estabilidade_sala", "estabilidade_horario"):
        for curso, info in detalhes.get(nome, {}).get("por_curso", {}).items():
            distribuir(nome, info["penalidade"], participantes(curso=curso))

    nome = "compactacao_curriculo"
    for curr, info in detalhes.get(nome, {}).get("por_curriculo", {}).items():
        for dia, det in info["por_dia"].items():
            for h in det["isoladas"]:
                distribuir(nome, 1, participantes(curriculo=curr, posicoes={(int(dia), h)}))

    nome = "janelas_professor"
    for prof, info in detalhes.get(nome, {}).get("por_professor", {}).items():
        for dia, det in info["dias"].items():
            # Cada intervalo é dividido entre as aulas que o delimitam.
            # A soma é contábil: não representa o delta de remoção dessas aulas.
            for intervalo in det["intervalos"]:
                pos = {(int(dia), intervalo["aula_anterior"]),
                       (int(dia), intervalo["aula_posterior"])}
                distribuir(nome, intervalo["quantidade"], participantes(professor=prof, posicoes=pos))

    nome = "optativas_turno"
    for item in detalhes.get(nome, {}).get("violacoes", []):
        distribuir(nome, item["penalidade"], [item["id_aula"]])

    nome = "sobrecarga_professor"
    for prof, info in detalhes.get(nome, {}).get("por_professor", {}).items():
        for item in info["dupla_jornada"]:
            pos = {(item["dia"], h) for h in item["periodos_mat"] + item["periodos_not"]}
            distribuir(nome, 1, participantes(professor=prof, posicoes=pos))
        for item in info["transicao_noturno_matutino"]:
            pos = {(item["dia_noturno"], h) for h in item["periodos_not"]} | {
                (item["dia_matutino"], h) for h in item["periodos_mat"]
            }
            distribuir(nome, 1, participantes(professor=prof, posicoes=pos))
    return custos
