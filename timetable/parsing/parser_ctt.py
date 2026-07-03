
"""
    Parser do formato `.ctt` utilizado no projeto de tabela-horário.

    Este módulo implementa a leitura de uma variação em português do formato CCTT/ITC (comumente associado ao ITC-2007), produzindo como saída uma instância `Problema` contendo todos os dados necessários para a etapa de construção/otimização da solução.

    Visão geral do formato
    ----------------------
    O arquivo é composto por:
    1) Header (linhas no formato "Chave: Valor"), antes da primeira seção.
    2) Seções, identificadas por uma linha terminando com ":".
    3) Um marcador opcional "FIM.", após o qual o parser ignora o restante.

    Regras de pré-processamento
    ---------------------------
    Antes do parsing estrutural, as linhas passam por limpeza:
    - Comentários são removidos: tudo após '#' ou '//' é descartado.
    - Linhas vazias são ignoradas.
    - Se existir uma linha "FIM.", o conteúdo abaixo dela não é processado.

    Seções suportadas
    -----------------
    As seções reconhecidas por este parser são:

    - CURSOS:
        Define os cursos (disciplinas) disponíveis.
        Cada linha contém campos como código do curso, período, professores possíveis, número de aulas do curso, parâmetros adicionais, número de alunos e tipo
        (sala/laboratório).

    - SALAS:
        Define salas físicas e suas capacidades.

    - LABS:
        Define laboratórios físicos e suas capacidades.

    - TURNOS:
        Define intervalos de períodos associados a um turno (por exemplo, Mat/Vesp/Not),
        permitindo mapear currículos para faixas de horários.

    - CURRICULA:
    Nova estrutura, digo, corrigida:
    <curriculo> <n_turnos> <turno1 ... turnoN> <n_obrig> <obrig...> <n_opt> <opt...>

        Define currículos, associando:
            - um código de currículo,
            - um turno,
            - e uma lista de cursos pertencentes ao currículo.
        O formato desta seção inclui blocos "quantidade + lista de códigos", que são acumulados em uma lista única.

    - AULAS_FIXAS:
        Define fixações no nível de curso (curso, dia, período).
        A conversão para o nível de aula expandida (Curso#1, Curso#2, ...) é realizada posteriormente por módulos de domínio/checagem.

    - INDISPONIBILIDADES:
        Define slots (dia, período) indisponíveis para cada curso.

    - PESOS:
        Lista de pesos normalmente associados a soft constraints em instâncias ITC.
        Neste estágio, o parser apenas lê e valida as contagens.

    Validações realizadas
    ---------------------
    O parser executa validações para garantir consistência mínima da instância:
    - Contagens lidas por seção podem ser comparadas aos valores declarados no header
    (quando presentes).
    - Currículos não podem referenciar cursos inexistentes.
    - Aulas fixas e indisponibilidades devem estar dentro do intervalo válido de dias
    e períodos.
    - Uma aula fixa não pode coincidir com uma indisponibilidade do mesmo curso.

    Observações de modelagem
    ------------------------
    - O parser lê cursos no nível do arquivo. A expansão em aulas (Curso#i) é feita
    posteriormente, pois o solver opera no nível de aula.
    - Professores em CURSOS são interpretados como uma lista de opções: múltiplos tokens
    são considerados múltiplos professores possíveis para o curso.
    - Linhas em seções desconhecidas são armazenadas em memória durante o parsing para
    apoiar depuração e evolução do formato.

    Função principal
    ----------------
    A função `load_ctt(...)` é a entrada principal do módulo e retorna um objeto `Problema`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from timetable.visualization.prints_debug import print_debug_parser


# ---------- Modelos (tenho que mover para timetable/models depois para ficar melhor organizado o código) ----------

@dataclass(frozen=True)
class Curso:
    codigo: str
    n_prof : int                 # o 2º campo (ex.: 1, 2, ...)
    professores: List[str]       # pode ter espaços
    aulas: int                   # nº de aulas
    min_dias_trabalho: int
    alunos: int
    tipo: str                    # 'S' (sala) ou 'L' (lab)


@dataclass(frozen=True)
class Sala:
    codigo: str
    capacidade: int


@dataclass(frozen=True)
class Laboratorio:
    codigo: str
    capacidade: int


@dataclass(frozen=True)
class Turno:
    nome: str
    periodo_inicio: int
    periodo_fim: int


@dataclass(frozen=True)
class Curriculo:
    codigo: str
    turnos: List[str]                 # ex.: ["Mat"] ou ["Mat","Vesp"]
    cursos_obrigatorios: List[str]
    cursos_optativos: List[str]

    @property
    def codigos_cursos(self) -> List[str]:
        # compatibilidade com o resto do código
        return self.cursos_obrigatorios + self.cursos_optativos


@dataclass(frozen=True)
class AulaFixa:
    codigo_curso: str
    dia: int
    horario: int  # índice do horário no dia; antes: horario
    sala: str | None = None



@dataclass(frozen=True)
class Indisponibilidade:
    codigo_curso: str
    dia: int
    horario: int  # índice do horário no dia; antes: horario



@dataclass
class Problema:
    nome: str
    dias: int
    horarios_por_dia: int
    cursos: Dict[str, Curso]
    salas: Dict[str, Sala]
    laboratorios: Dict[str, Laboratorio]
    turnos: Dict[str, Turno]
    curriculos: Dict[str, Curriculo]
    aulas_fixas: List[AulaFixa]
    indisponibilidades: List[Indisponibilidade]
    pesos: List[int]
    pesos_soft: Dict[str, float] = field(default_factory=dict)

    @property
    def total_periodos(self) -> int:
        return self.dias * self.horarios_por_dia



# ---------- Utilitários ----------

def _remover_comentario(linha: str) -> str:
    linha = linha.split("#", 1)[0]
    linha = linha.split("//", 1)[0]
    return linha.strip()


def _parse_header_kv(linha: str) -> Tuple[str, str]:
    if ":" not in linha:
        raise ValueError(f"Header inválido (esperado 'Chave: Valor'): {linha!r}")
    k, v = linha.split(":", 1)
    return k.strip(), v.strip()


def _int_obrigatorio(header: Dict[str, str], chave: str) -> int:
    if chave not in header:
        raise KeyError(f"Header sem a chave obrigatória: {chave}")
    try:
        return int(header[chave])
    except ValueError as e:
        raise ValueError(f"Header {chave!r} precisa ser inteiro, veio: {header[chave]!r}") from e


def _int_header(header: Dict[str, str], chave: str, padrao: int) -> int:
    if chave not in header:
        return padrao
    try:
        return int(header[chave])
    except ValueError as e:
        raise ValueError(f"Header {chave!r} precisa ser inteiro, veio: {header[chave]!r}") from e


# ---------- Parser ----------

def load_ctt(path: str | Path, debug: bool = False) -> Problema:
    """
    Lê um arquivo .ctt (variação PT do CCTT/ITC-2007) e retorna um objeto Problema.

    - Ignora comentários (# e //)
    - Remove linhas vazias
    - Corta tudo após 'FIM.' (inclusive)
    - Faz validações de contagem e consistência
    - Se debug=True, imprime um resumo de parsing
    """
    path = Path(path)

    linhas_raw = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    linhas = [_remover_comentario(linha) for linha in linhas_raw]
    linhas = [linha for linha in linhas if linha]

    # corta no "FIM." (ignora o que vier abaixo)
    corte: Optional[int] = None
    for idx, linha in enumerate(linhas):
        if linha.strip().upper() == "FIM.":
            corte = idx
            break
    if corte is not None:
        linhas = linhas[:corte]

    header: Dict[str, str] = {}

    cursos:       Dict[str, Curso] = {}
    salas:        Dict[str, Sala]  = {}
    laboratorios: Dict[str, Laboratorio] = {}
    turnos:       Dict[str, Turno] = {}
    curriculos:   Dict[str, Curriculo] = {}
    aulas_fixas:  List[AulaFixa]      = []
    indisps:      List[Indisponibilidade] = []
    pesos:        List[int] = []
    pesos_soft_lidos: Dict[str, float] = {}

    # Para não “perder” conteúdo
    linhas_desconhecidas: List[Tuple[Optional[str], str]] = []
    secoes_vistas: List[str] = []

    secao: Optional[str] = None

    def _set_secao(s: str) -> None:
        nonlocal secao
        secao = s.strip().rstrip(":").upper()
        secoes_vistas.append(secao)

    i = 0

    # --- HEADER: até a primeira seção (linha terminando com ':')
    while i < len(linhas) and not linhas[i].endswith(":"):
        key, v = _parse_header_kv(linhas[i])
        header[key] = v
        i += 1

    # campos obrigatórios
    dias = _int_obrigatorio(header, "Dias")
    # Rótulo novo "Horarios_por_dia" com fallback ao antigo "Periodos_por_dia" (compat).
    _chave_hpd = "Horarios_por_dia" if "Horarios_por_dia" in header else "Periodos_por_dia"
    horarios_por_dia = _int_obrigatorio(header, _chave_hpd)
    nome = header.get("Nome", path.stem)

    # --- SEÇÕES
    while i < len(linhas):
        linha = linhas[i]

        if linha.endswith(":"):
            _set_secao(linha)
            i += 1
            continue

        if secao == "CURSOS":
            partes = linha.split()
            if len(partes) < 6:
                raise ValueError(f"Linha inválida em CURSOS (muito curta): {linha!r}")

            codigo = partes[0]
            if codigo in cursos:
                raise ValueError(f"Curso duplicado em CURSOS: {codigo!r}")

            # Formato NOVO (único aceito):
            # <curso> <n_prof> <prof1 ... profN> <aulas> <min_dias> <alunos> <tipo>

            try:
                n_prof = int(partes[1])
            except ValueError as e:
                raise ValueError(
                    f"CURSOS {codigo}: n_prof inválido (2º token precisa ser int), veio: {partes[1]!r} | linha={linha!r}"
                ) from e

            if n_prof <= 0:
                raise ValueError(f"CURSOS {codigo}: n_prof deve ser >= 1, veio {n_prof} | linha={linha!r}")

            # total esperado de tokens = 1 (curso) + 1 (n_prof) + n_prof (nomes) + 4 (aulas, min_dias, alunos, tipo)
            esperado = 1 + 1 + n_prof + 4
            if len(partes) != esperado:
                raise ValueError(
                    f"CURSOS {codigo}: quantidade de tokens inválida. "
                    f"Esperado {esperado} (= 2 + {n_prof} + 4), veio {len(partes)} | linha={linha!r}"
                )

            professores = partes[2 : 2 + n_prof]

            try:
                aulas = int(partes[2 + n_prof])
                min_dias = int(partes[3 + n_prof])
                alunos = int(partes[4 + n_prof])
            except ValueError as e:
                raise ValueError(
                    f"CURSOS {codigo}: campos finais inválidos (aulas/min_dias/alunos precisam ser int) | linha={linha!r}"
                ) from e

            tipo = partes[5 + n_prof]
            if tipo not in ("S", "L"):
                raise ValueError(f"CURSOS {codigo}: tipo inválido (esperado 'S' ou 'L'), veio {tipo!r} | linha={linha!r}")

            # Observação: no formato novo NÃO existe "horario".
            # Para manter compatibilidade com o restante do código, setamos 1 (ou 0, se preferir).
            cursos[codigo] = Curso(
                codigo=codigo,
                n_prof=n_prof,
                professores=professores,
                aulas=aulas,
                min_dias_trabalho=min_dias,
                alunos=alunos,
                tipo=tipo,
            )

        elif secao == "SALAS":
            partes = linha.split()
            if len(partes) != 2:
                raise ValueError(f"Linha inválida em SALAS: {linha!r}")
            cod_sala, cap = partes
            if cod_sala in salas:
                raise ValueError(f"Sala duplicada em SALAS: {cod_sala!r}")
            salas[cod_sala] = Sala(cod_sala, int(cap))

        elif secao == "LABS":
            partes = linha.split()
            if len(partes) != 2:
                raise ValueError(f"Linha inválida em LABS: {linha!r}")
            cod_lab, cap = partes
            if cod_lab in laboratorios:
                raise ValueError(f"Laboratório duplicado em LABS: {cod_lab!r}")
            laboratorios[cod_lab] = Laboratorio(cod_lab, int(cap))

        elif secao == "TURNOS":
            partes = linha.split()
            if len(partes) != 3:
                raise ValueError(f"Linha inválida em TURNOS: {linha!r}")
            nome_turno, ini, fim = partes
            if nome_turno in turnos:
                raise ValueError(f"Turno duplicado em TURNOS: {nome_turno!r}")
            turnos[nome_turno] = Turno(nome_turno, int(ini), int(fim))

        elif secao == "CURRICULA":
            partes = linha.split()
            if len(partes) < 6:
                raise ValueError(f"Linha inválida em CURRICULA: {linha!r}")

            cod_cur = partes[0]
            if cod_cur in curriculos:
                raise ValueError(f"Currículo duplicado em CURRICULA: {cod_cur!r}")

            # <n_turnos> <turno1...turnoN>
            try:
                n_turnos = int(partes[1])
            except ValueError as e:
                raise ValueError(f"CURRICULA {cod_cur}: n_turnos inválido: {partes[1]!r}") from e

            if n_turnos <= 0:
                raise ValueError(f"CURRICULA {cod_cur}: n_turnos deve ser >= 1, veio {n_turnos}")

            if len(partes) < 2 + n_turnos + 1:
                raise ValueError(f"CURRICULA {cod_cur}: faltam tokens para os turnos: {linha!r}")

            turnos_cur = partes[2:2 + n_turnos]

            # valida se turnos existem na seção TURNOS
            for t in turnos_cur:
                if t not in turnos:
                    raise ValueError(f"CURRICULA {cod_cur}: turno {t!r} não existe em TURNOS")

            k = 2 + n_turnos  # próximo token após os turnos

            # <n_obrig> <obrig...>
            try:
                n_obrig = int(partes[k])
            except ValueError as e:
                raise ValueError(f"CURRICULA {cod_cur}: n_obrig inválido: {partes[k]!r}") from e
            k += 1

            if n_obrig < 0:
                raise ValueError(f"CURRICULA {cod_cur}: n_obrig não pode ser negativo: {n_obrig}")

            if k + n_obrig > len(partes):
                raise ValueError(f"CURRICULA {cod_cur}: n_obrig={n_obrig} extrapola o fim da linha")

            obrig = partes[k:k + n_obrig]
            k += n_obrig

            # <n_opt> <opt...>
            if k >= len(partes):
                raise ValueError(f"CURRICULA {cod_cur}: faltou n_opt e optativas: {linha!r}")

            try:
                n_opt = int(partes[k])
            except ValueError as e:
                raise ValueError(f"CURRICULA {cod_cur}: n_opt inválido: {partes[k]!r}") from e
            k += 1

            if n_opt < 0:
                raise ValueError(f"CURRICULA {cod_cur}: n_opt não pode ser negativo: {n_opt}")

            if k + n_opt > len(partes):
                raise ValueError(f"CURRICULA {cod_cur}: n_opt={n_opt} extrapola o fim da linha")

            opt = partes[k:k + n_opt]
            k += n_opt

            # sobrou lixo?
            if k != len(partes):
                raise ValueError(f"CURRICULA {cod_cur}: tokens extras no fim da linha: {partes[k:]}")

            curriculos[cod_cur] = Curriculo(
                codigo=cod_cur,
                turnos=turnos_cur,
                cursos_obrigatorios=obrig,
                cursos_optativos=opt,
            )

        elif secao == "AULAS_FIXAS":
            partes = linha.split()
            if len(partes) not in (3, 4):
                raise ValueError(
                    f"Linha inválida em AULAS_FIXAS (esperado 3 ou 4 campos: "
                    f"curso dia horario [sala]): {linha!r}"
                )
            codigo_curso = partes[0]
            dia          = int(partes[1])
            horario      = int(partes[2])
            sala         = partes[3] if len(partes) == 4 else None
            aulas_fixas.append(AulaFixa(codigo_curso, dia, horario, sala))

        elif secao == "INDISPONIBILIDADES":
            partes = linha.split()
            if len(partes) != 3:
                raise ValueError(f"Linha inválida em INDISPONIBILIDADES: {linha!r}")
            codigo_curso, dia_s, periodo_s = partes
            dia = int(dia_s)
            horario = int(periodo_s)
            indisps.append(Indisponibilidade(codigo_curso, dia, horario))

        elif secao == "PESOS":
            partes = linha.split()
            try:
                pesos.extend(int(x) for x in partes)
            except ValueError as e:
                raise ValueError(f"Linha inválida em PESOS (esperado ints): {linha!r}") from e

        elif secao == "PESOS_SOFT":
            partes = linha.split()
            if len(partes) != 2:
                raise ValueError(
                    f"Linha inválida em PESOS_SOFT (esperado 'nome_restricao peso'): {linha!r}"
                )
            nome_restricao, peso_str = partes
            try:
                pesos_soft_lidos[nome_restricao] = float(peso_str)
            except ValueError as e:
                raise ValueError(
                    f"PESOS_SOFT: peso inválido para {nome_restricao!r}: {peso_str!r}"
                ) from e

        else:
            linhas_desconhecidas.append((secao, linha))

        i += 1

    # --------- Validações com header (sempre ativas) ---------

    exp_cursos = _int_header(header, "Disciplinas", len(cursos))
    exp_salas = _int_header(header, "Salas", len(salas))
    exp_labs = _int_header(header, "Labs", len(laboratorios))
    exp_turnos = _int_header(header, "Turnos", len(turnos))
    exp_curriculos = _int_header(header, "Curriculos", len(curriculos))
    exp_fix = _int_header(header, "Aulas_Fixas", len(aulas_fixas))
    exp_ind = _int_header(header, "Indisponibilidades", len(indisps))
    exp_pesos = _int_header(header, "Pesos", len(pesos))

    if len(cursos) != exp_cursos:
        raise ValueError(f"CURSOS lidos={len(cursos)} esperado={exp_cursos}")
    if len(salas) != exp_salas:
        raise ValueError(f"SALAS lidas={len(salas)} esperado={exp_salas}")
    if len(laboratorios) != exp_labs:
        raise ValueError(f"LABS lidos={len(laboratorios)} esperado={exp_labs}")
    if len(turnos) != exp_turnos:
        raise ValueError(f"TURNOS lidos={len(turnos)} esperado={exp_turnos}")
    if len(curriculos) != exp_curriculos:
        raise ValueError(f"CURRICULA lidos={len(curriculos)} esperado={exp_curriculos}")
    if len(aulas_fixas) != exp_fix:
        raise ValueError(f"AULAS_FIXAS lidas={len(aulas_fixas)} esperado={exp_fix}")
    if len(indisps) != exp_ind:
        raise ValueError(f"INDISPONIBILIDADES lidas={len(indisps)} esperado={exp_ind}")
    if len(pesos) != exp_pesos:
        raise ValueError(f"PESOS lidos={len(pesos)} esperado={exp_pesos}")

    # --------- Sanity checks ---------

    # currículos não podem referenciar cursos inexistentes
    for cur in curriculos.values():
        for codigo_curso in cur.codigos_cursos:
            if codigo_curso not in cursos:
                raise ValueError(f"Currículo {cur.codigo!r} referencia curso inexistente: {codigo_curso!r}")

    # aulas fixas / indisponibilidades dentro do range
    for af in aulas_fixas:
        if af.codigo_curso not in cursos:
            raise ValueError(f"AULAS_FIXAS referencia curso inexistente: {af.codigo_curso!r}")
        if not (0 <= af.dia < dias):
            raise ValueError(f"Aula fixa com dia fora do range: {af}")
        if not (0 <= af.horario < horarios_por_dia):
            raise ValueError(f"Aula fixa com período fora do range: {af}")

    for ind in indisps:
        if ind.codigo_curso not in cursos:
            raise ValueError(f"INDISPONIBILIDADES referencia curso inexistente: {ind.codigo_curso!r}")
        if not (0 <= ind.dia < dias):
            raise ValueError(f"Indisponibilidade com dia fora do range: {ind}")
        if not (0 <= ind.horario < horarios_por_dia):
            raise ValueError(f"Indisponibilidade com período fora do range: {ind}")

    # aula fixa não pode coincidir com indisponibilidade
    set_ind = {(u.codigo_curso, u.dia, u.horario) for u in indisps}
    for af in aulas_fixas:
        if (af.codigo_curso, af.dia, af.horario) in set_ind:
            raise ValueError(f"Aula fixa em período indisponível: {(af.codigo_curso, af.dia, af.horario)}")

    # --------- Debug  ---------

    # if debug:
    #     print("\n--- DEBUG PARSER CTT ---")
    #     print("Arquivo:", path)
    #     print("Instância:", nome)
    #     print("Dias:", dias, "Períodos/dia:", horarios_por_dia, "Total:", dias * horarios_por_dia)
    #     print("Seções vistas:", secoes_vistas)
    #     print("Cursos:", len(cursos))
    #     for cod in sorted(cursos.keys()):
    #         c = cursos[cod]
    #         print(
    #             f"  {cod}: periodo={c.horario}, professores={c.professores}, aulas={c.aulas}, "
    #             f"min_dias={c.min_dias_trabalho}, alunos={c.alunos}, tipo={c.tipo}"
    #         )
    #     print("\nSalas:", len(salas), {k: v.capacidade for k, v in salas.items()})
    #     print("Labs:", len(laboratorios), {k: v.capacidade for k, v in laboratorios.items()})
    #     print("Turnos:", len(turnos), {k: (v.periodo_inicio, v.periodo_fim) for k, v in turnos.items()})
    #     print(
    #         "Currículos:", len(curriculos),
    #         {
    #             k: (v.turnos, v.cursos_obrigatorios, v.cursos_optativos)
    #             for k, v in curriculos.items()
    #         }
    #     )
    #     print("\nAulas fixas:", len(aulas_fixas), aulas_fixas[:10])
    #     print("Indisp.:", len(indisps), indisps[:10])
    #     print("Pesos:", len(pesos), pesos)
    #     if linhas_desconhecidas:
    #         print("\nLinhas desconhecidas (até 20):")
    #         for s, ln in linhas_desconhecidas[:20]:
    #             print(f"  secao={s!r} -> {ln!r}")
    #     print("--- FIM DEBUG ---\n")

    problema = Problema(
        nome=nome,
        dias=dias,
        horarios_por_dia=horarios_por_dia,
        cursos=cursos,
        salas=salas,
        laboratorios=laboratorios,
        turnos=turnos,
        curriculos=curriculos,
        aulas_fixas=aulas_fixas,
        indisponibilidades=indisps,
        pesos=pesos,
        pesos_soft=pesos_soft_lidos,
    )

    if debug:
        print_debug_parser(
            problema=problema,
            caminho_arquivo=str(path),
            secoes_vistas=secoes_vistas,
            # linhas_desconhecidas=linhas_desconhecidas,
        )

    return problema