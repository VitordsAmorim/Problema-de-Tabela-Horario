import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


def _extrair_disciplina_base(valor: str) -> str | None:
    """
    Extrai o código da disciplina a partir do texto da célula.
    Ex.: "ArcTec#3" -> "ArcTec"
    Retorna None para célula vazia.
    """
    if valor is None:
        return None
    s = str(valor).strip()
    if not s:
        return None
    # pega antes do "#", se existir
    return s.split("#", 1)[0].strip() if "#" in s else s


def salvar_grade_pdf(
        df,
        titulo: str,
        caminho_pdf: str | None = None,
        professor_por_aula: dict[str, str] | None = None,
        alunos_por_aula: dict[str, int] | None = None,   # <<< add
        pdf: PdfPages | None = None,
        ):
    """
    Salva a grade como tabela visual em PDF.

    - Colore cada célula conforme a disciplina (mesma cor para ArcTec#1..#n).
    - Opcional: mostra o professor abaixo do id da aula, usando professor_por_aula[id_aula] = "Nome".
    """
    professor_por_aula = professor_por_aula or {}
    alunos_por_aula = alunos_por_aula or {}

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.axis("off")

    tabela = ax.table(
        cellText=df.values,
        rowLabels=df.index,
        colLabels=df.columns,
        loc="center",
        cellLoc="center",
        rowLoc="center",
    )

    # === CÉLULA DO CANTO SUPERIOR ESQUERDO ===
    cel_col_header = tabela[(0, 0)]   # cabeçalho das colunas
    cel_row_label = tabela[(1, -1)]   # rótulo da primeira linha
    w = cel_row_label.get_width()
    h = cel_col_header.get_height()

    cel = tabela.add_cell(0, -1, width=w, height=h, text="Período/Dia", loc="center")
    cel.set_text_props(fontweight="bold")
    cel.set_edgecolor(cel_col_header.get_edgecolor())
    cel.set_facecolor(cel_col_header.get_facecolor())

    # === PALETA CLARA (boa legibilidade) ===
    paleta = [
        "#DCEBFF",  # azul bem claro
        "#E3F7E8",  # verde bem claro
        "#FFF4D6",  # amarelo bem claro
        "#FADDE1",  # rosa bem claro
        "#EADCF8",  # roxo bem claro
        "#D9F2F2",  # ciano bem claro
        "#FFE3C7",  # laranja bem claro
        "#E8E8E8",  # cinza bem claro
    ]

    cor_por_disciplina: dict[str, str] = {}
    idx_cor = 0

    # === PINTAR CÉLULAS + COLOCAR "AULA\nPROF" ===
    n_linhas = df.shape[0]
    n_cols = df.shape[1]

    # Observação: as células de dados na table começam em (1, 0)
    for r in range(n_linhas):
        for c in range(n_cols):
            valor = df.iat[r, c]
            texto = "" if valor is None else str(valor).strip()

            celula = tabela[(r + 1, c)]  # dados

            if not texto:
                # vazio -> branco
                celula.set_facecolor("white")
                continue

            disciplina = _extrair_disciplina_base(texto)
            if disciplina is None:
                celula.set_facecolor("white")
                continue

            if disciplina not in cor_por_disciplina:
                cor_por_disciplina[disciplina] = paleta[idx_cor % len(paleta)]
                idx_cor += 1

            celula.set_facecolor(cor_por_disciplina[disciplina])

            # texto em 2 linhas: "ArcTec#3\nIndaco"
            # prof = professor_por_aula.get(texto, "")
            # if prof:
            #     celula.get_text().set_text(f"{texto}\n{prof}")
            # else:
            #     celula.get_text().set_text(texto)

            # celula.get_text().set_fontweight("bold")

            prof = professor_por_aula.get(texto, "")
            alunos = alunos_por_aula.get(texto, None)

            linha1 = texto if alunos is None else f"{texto} ({alunos})"

            if prof:
                celula.get_text().set_text(f"{linha1}\n{prof}")
            else:
                celula.get_text().set_text(linha1)

    tabela.auto_set_font_size(False)
    tabela.set_fontsize(8)
    tabela.scale(1, 1.9)  # um pouco mais alto pra caber 2 linhas

    plt.title(titulo)

    # plt.savefig(caminho_pdf, bbox_inches="tight")
    # plt.close(fig)

    # === Unificar todos os pdf em um único arquivo de saída ===
    if pdf is not None:
        pdf.savefig(fig, bbox_inches="tight")  # salva como uma página
    else:
        if caminho_pdf is None:
            raise ValueError("Informe caminho_pdf ou pdf=PdfPages(...)")
        plt.savefig(caminho_pdf, bbox_inches="tight")

    plt.close(fig)
