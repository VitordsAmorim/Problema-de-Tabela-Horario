#!/usr/bin/env python3
"""
Remove travessao (U+2014) e meia-risca (U+2013) usados como pausa, aparte ou
faixa, em todos os arquivos de texto versionados do projeto.

MOTIVO
------
Preferencia de escrita do projeto: nao usar travessao nem meia-risca como pausa
ou aparte, em nenhum contexto (documento, codigo, comentario). A substituicao
correta depende do contexto, entao a troca NAO e um `sed` cego: este script
aplica regras ordenadas e reporta quantas vezes cada uma disparou, alem de
listar o que caiu no balde manual.

Uso:
    python scripts/manutencao/limpar_travessoes.py            # modo seco
    python scripts/manutencao/limpar_travessoes.py --aplicar
    python scripts/manutencao/limpar_travessoes.py --relatorio /tmp/rel.txt

REGRAS, na ordem em que sao tentadas
------------------------------------
R1  faixa           `1–10`, `C1–C4`, `255–282`, `seg–sex`  ->  hifen ASCII
R2  marcador        `"—"` isolado como celula/valor ausente ->  `"-"`
R3  rotulo negrito  `**Rotulo** — texto`                   ->  `**Rotulo:** texto`
R4  fim de linha    `... —\n`                              ->  `...:\n`
R5  virgula dupla   `..., — ...` / `... —, ...`            ->  remove o travessao
R6  par de apartes  `A — B — C` na mesma frase             ->  `A (B) C`
R7  dentro de ( )   `(texto — texto)`                      ->  `, `
R8  linha de tabela `| a — b |`                            ->  `, `
R9  conjuncao       ` — e ` / ` — mas ` / ` — ou `          ->  `, `
R10 explicacao      aparte que fecha a frase, sem `:` nela ->  `: `
R11 resto                                                  ->  `, `

EXCECOES (nao mexer): titulo de referencia bibliografica em que o travessao
pertence ao nome publicado, como "Constraint Programming—CP98".
"""
from __future__ import annotations

import argparse
import io
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

EM, EN = "—", "–"

EXTENSOES = {
    ".py", ".md", ".txt", ".tex", ".sh", ".ps1", ".bat", ".r", ".toml",
    ".json", ".bib", ".sty", ".java", ".latexmkrc", ".gitattributes",
    ".gitignore", "",
}

# ARQUIVOS FORA DA VARREDURA (2026-09-06)
# Este script se incluia na propria varredura, e o resultado era autodestrutivo:
# a linha `EM, EN = "\u2014", "\u2013"` virava `EM, EN = "-", "\u2013"` e a tabela de
# regras da docstring perdia os caracteres que ela documenta. Os outros dois sao
# registros que CITAM os caracteres ("872 linhas com ..."), e trocar apagaria o
# proprio registro.
AUTOEXCLUIDOS = {
    "scripts/manutencao/limpar_travessoes.py",
    # Area de DADOS. O campo "fonte" registra a procedencia do documento que
    # originou a oferta, e reescrever a procedencia e alterar rastreabilidade,
    # nao estilo. Mesmo principio que trata as instancias como somente leitura.
    "data/pacotes_instancias/ufes/VIX_20262/dados_derivados/oferta_di_20262.json",
}

# Trechos preservados na integra: o travessao faz parte do nome publicado da
# referencia, trocar seria citar errado.
EXCECOES = (
    "Constraint Programming" + EM + "CP98",
    "Constraint Programming" + EM + "CP",
)

FIM_DE_FRASE = ".!?;"

# Casos em que o travessao abre a linha, continuando a frase da linha anterior.
# A pontuacao correta depende do que a frase diz, entao cada um foi decidido a
# mao e fica registrado aqui em vez de virar regra generica. Formato:
# (caminho, trecho_antes, trecho_depois).
DECISOES_MANUAIS = [
    ("CHANGELOG.md",
     "ficam de fora por ora\n  " + EM + " a de sala",
     "ficam de fora por ora,\n  a de sala"),
    ("docs/historico/CONTINUACAO_PROJETO.md",  # movido em 09/09/2026
     "impedia a VIX de alocar tudo**\n" + EM + " \u2705",
     "impedia a VIX de alocar tudo**:\n\u2705"),
    ("docs/analises.md",
     "no regime atual de 200 iters\n" + EM + " j\u00e1 \u00e9",
     "no regime atual de 200 iters,\nj\u00e1 \u00e9"),
    ("timetable/experiments/runner.py",
     'nao foi removido "\n            "' + EM + ' reativacao',
     'nao foi removido: "\n            "reativacao'),
    ("docs/guias/reparos/README.md",
     "por rodadas " + EM + "<br/>insere",
     "por rodadas,<br/>insere"),
    ("timetable/solver/alns/ufes/destrutivos.py",
     "``sobrecarga_professor_destroy``" + EM + " aulas",
     "``sobrecarga_professor_destroy``: aulas"),
]

# Sequencias que nao deveriam existir depois da troca. Se aparecerem, o script
# avisa em vez de gravar silenciosamente pontuacao dobrada.
# Palavras que, vindo depois de um aparte fechado em parenteses, exigem virgula
# antes: "(...) mas", "(...) de modo que". Sem elas o parentese fecha e a frase
# segue direto, que e o caso mais comum.
CONECTIVOS = (
    "mas", "porem", "por\u00e9m", "ou", "nem", "embora", "ainda", "apesar",
    "mesmo", "de modo", "de forma", "enquanto", "ao passo",
)

SUSPEITAS = (",,", "::", " ,", " :", ",:", ":,", ".,", ".:", ";,", "(,", "(:")


def _protege(texto: str) -> tuple[str, list[str]]:
    guardados: list[str] = []
    for i, trecho in enumerate(EXCECOES):
        if trecho in texto:
            marca = f"\x00EXC{i}\x00"
            texto = texto.replace(trecho, marca)
            guardados.append(trecho)
        else:
            guardados.append("")
    return texto, guardados


def _restaura(texto: str, guardados: list[str]) -> str:
    for i, trecho in enumerate(guardados):
        if trecho:
            texto = texto.replace(f"\x00EXC{i}\x00", trecho)
    return texto


def _dentro_de_parenteses(linha: str, pos: int) -> bool:
    """Verdadeiro se `pos` esta dentro de um `(` ainda nao fechado na linha."""
    return linha.count("(", 0, pos) > linha.count(")", 0, pos)


def _fecha_a_frase(texto: str, pos: int) -> bool:
    """O aparte que comeca em `pos` se estende ate o fim da frase?"""
    resto = texto[pos + 1 :]
    corte = len(resto)
    for m in re.finditer(r"[.!?](?:\s|$)|\n\n", resto):
        corte = m.start()
        break
    return EM not in resto[:corte] and EN not in resto[:corte]


def _frase_ja_tem_dois_pontos(texto: str, pos: int) -> bool:
    ini = 0
    for m in re.finditer(r"[.!?](?:\s|$)|\n\n", texto[:pos]):
        ini = m.end()
    fim = len(texto)
    for m in re.finditer(r"[.!?](?:\s|$)|\n\n", texto[pos + 1 :]):
        fim = pos + 1 + m.start()
        break
    return ":" in texto[ini:fim]


def transforma(texto: str, contador: Counter, manual: list[str], arquivo: str) -> str:
    texto, guardados = _protege(texto)

    # R0a: decisoes manuais (travessao abrindo linha).
    for arq, velho, novo in DECISOES_MANUAIS:
        if arquivo == arq and velho in texto:
            texto = texto.replace(velho, novo)
            contador["R0a decisao manual"] += 1

    # R0b: celula de tabela vazia. Em `| — | — |` os padroes se sobrepoem, por
    # isso o laco: cada passada resolve uma celula.
    while True:
        texto, n = re.subn(r"\|[ \t]*" + EM + r"[ \t]*(?=\|)", "| - ", texto)
        if not n:
            break
        contador["R0b celula vazia"] += n
    texto, n = re.subn(r"(\|[ \t]*)" + EM + r"[ \t]+(?=\S)", r"\1- ", texto)
    contador["R0b celula vazia"] += n

    # R0c: travessao abrindo string literal, usado como "nenhum".
    for q in ('"', "'"):
        texto, n = re.subn(re.escape(q) + EM + r"[ \t]+", q + "- ", texto)
        contador["R0c valor ausente"] += n

    # R0d: travessao sem espaco a esquerda mas com espaco a direita (tipico
    # depois de `codigo` entre backticks). E rotulo, entao dois-pontos.
    texto, n = re.subn(r"(?<=[\w`])" + EM + r"[ \t]+", ": ", texto)
    contador["R0d rotulo colado"] += n

    # R1: faixas. Meia-risca entre alfanumericos, sem espaco, vira hifen.
    def _faixa(m: re.Match) -> str:
        contador["R1 faixa"] += 1
        return m.group(1) + "-" + m.group(2)

    texto = re.sub(r"([\w¹²³⁰-⁹])" + EN + r"([\w¹²³⁰-⁹])",
                   _faixa, texto)

    # R2: marcador de valor ausente, travessao isolado entre delimitadores.
    for antes, depois in (('"', '"'), ("'", "'"), ("| ", " |")):
        alvo = antes + EM + depois
        n = texto.count(alvo)
        if n:
            contador["R2 marcador"] += n
            texto = texto.replace(alvo, antes + "-" + depois)

    # R3b: travessao DENTRO de um trecho em negrito, no inicio da linha.
    def _rotulo_interno(m: re.Match) -> str:
        contador["R3b rotulo interno"] += 1
        return f"{m.group(1)}{m.group(2)}**{m.group(3)}: {m.group(4)}**"

    texto = re.sub(
        r"(^|\n)([ \t]*(?:[-*+][ \t]+|\d+\.[ \t]+)?)\*\*([^*\n]{1,60}?)[ \t]+" + EM
        + r"[ \t]+([^*\n]{1,80}?)\*\*",
        _rotulo_interno, texto)

    # R3: rotulo em negrito no inicio de linha ou de item.
    def _rotulo(m: re.Match) -> str:
        rot = m.group(3)
        if ":" in rot:
            # O rotulo ja tem dois-pontos dentro (tipicamente posto pela R3b).
            # Um segundo dois-pontos na mesma expressao seria pontuacao dobrada.
            contador["R3 rotulo negrito (virgula, ja tinha :)"] += 1
            return f"{m.group(1)}{m.group(2)}**{rot}** "
        contador["R3 rotulo negrito"] += 1
        return f"{m.group(1)}{m.group(2)}**{rot.rstrip(':')}:** "

    texto = re.sub(r"(^|\n)([ \t]*(?:[-*+][ \t]+|\d+\.[ \t]+)?)\*\*([^*\n]{1,80}?)\*\*[ \t]+" + EM + r"[ \t]+",
                   _rotulo, texto)

    # R4: travessao encostado no fim da linha.
    def _fim_linha(m: re.Match) -> str:
        contador["R4 fim de linha"] += 1
        return ":" + m.group(1)

    texto = re.sub(r"[ \t]+" + EM + r"[ \t]*(\n)", _fim_linha, texto)

    # R5b: travessao depois de ponto final. A frase ja terminou, entao o
    # travessao nao tem funcao: sai, e a proxima palavra vira maiuscula.
    def _pos_ponto(m: re.Match) -> str:
        contador["R5b depois de ponto"] += 1
        return m.group(1) + " " + m.group(2).upper()

    texto = re.sub(r"([.!?])[ \t]+" + EM + r"[ \t]+([a-z\u00e0-\u00ff])", _pos_ponto, texto)

    # R5: travessao colado em virgula ou ponto-e-virgula, em qualquer ordem.
    for pat, rep, nome in (
        (r",[ \t]*" + EM + r"[ \t]*", ", ", "R5 virgula dupla"),
        (r"[ \t]*" + EM + r"[ \t]*,[ \t]*", ", ", "R5 virgula dupla"),
        (r";[ \t]*" + EM + r"[ \t]*", "; ", "R5 virgula dupla"),
    ):
        texto, n = re.subn(pat, rep, texto)
        contador[nome] += n

    # R6: par de apartes na mesma frase vira parenteses. Tres travas, todas
    # aprendidas em teste seco: o par NAO pode atravessar `|` (senao o
    # parentese abre numa celula de tabela e fecha na seguinte), o miolo NAO
    # pode ja conter parentese (viraria parentese aninhado) e o par nao pode
    # estar dentro de um parentese aberto na mesma linha.
    def _par(m: re.Match) -> str:
        miolo = m.group(1).strip()
        if any(c in miolo for c in "()|"):
            return m.group(0)
        ini_linha = texto.rfind("\n", 0, m.start()) + 1
        if _dentro_de_parenteses(texto[ini_linha:m.end()], m.start() - ini_linha):
            return m.group(0)
        depois = texto[m.end():m.end() + 24].lstrip().lower()
        virgula = "," if any(depois.startswith(c) for c in CONECTIVOS) else ""
        contador["R6 par de apartes"] += 1
        return " (" + miolo + ")" + virgula + " "

    texto = re.sub(
        r"[ \t]" + EM + r"[ \t]([^\n" + EM + EN + FIM_DE_FRASE + r"]{3,120}?)[ \t]" + EM + r"[ \t]",
        _par, texto)

    # R7 a R11: as ocorrencias restantes, uma a uma, da direita para a esquerda
    # (assim os indices ja calculados nao se deslocam).
    posicoes = [m.start() for m in re.finditer("[" + EM + EN + "]", texto)]
    for pos in reversed(posicoes):
        ini_linha = texto.rfind("\n", 0, pos) + 1
        fim_linha = texto.find("\n", pos)
        fim_linha = len(texto) if fim_linha == -1 else fim_linha
        linha = texto[ini_linha:fim_linha]
        rel = pos - ini_linha

        # Sem espaco de um dos lados: nao e pausa, vai para o balde manual.
        if not (texto[pos - 1] in " \t" and texto[pos + 1 : pos + 2] in (" ", "\t")):
            manual.append(f"{arquivo}: {linha.strip()[:160]}")
            contador["MANUAL sem espacos"] += 1
            continue

        # R6b: sobraram DOIS travessoes na mesma linha (tipico de lista alinhada
        # `nome — secao — descricao`). O primeiro separa rotulo de conteudo, o
        # segundo separa itens: dois-pontos e virgula, nessa ordem. Sem isto a
        # escolha sai invertida em metade das linhas do mesmo bloco.
        na_linha = [i for i, c in enumerate(linha) if c in (EM, EN)]
        if len(na_linha) == 2 and not linha.lstrip().startswith("|"):
            rep = ": " if rel == na_linha[0] else ", "
            nome = "R6b dois na mesma linha"
        elif _dentro_de_parenteses(linha, rel):
            rep, nome = ", ", "R7 dentro de parenteses"
        elif linha.lstrip().startswith("|"):
            rep, nome = ", ", "R8 linha de tabela"
        elif re.match(r"[ \t](?:e|mas|ou|nem|porem|por[eé]m)[ \t]", texto[pos + 1 : pos + 10]):
            rep, nome = ", ", "R9 conjuncao"
        elif _fecha_a_frase(texto, pos) and not _frase_ja_tem_dois_pontos(texto, pos):
            rep, nome = ": ", "R10 explicacao"
        else:
            rep, nome = ", ", "R11 resto"

        contador[nome] += 1
        j = pos
        while j > 0 and texto[j - 1] in " \t":
            j -= 1
        k = pos + 1
        while k < len(texto) and texto[k] in " \t":
            k += 1
        # Em bloco alinhado por coluna (2+ espacos antes do travessao), a
        # descricao tem de continuar na MESMA coluna, senao a lista vira
        # serrilhada. Como o travessao vale 1 caractere e a pontuacao tambem,
        # basta preservar a largura total do trecho substituido.
        largura = k - j
        if pos - j >= 2:
            texto = texto[:j] + rep[0] + " " * (largura - 1) + texto[k:]
        else:
            texto = texto[:j] + rep + texto[k:]

    return _restaura(texto, guardados)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--aplicar", action="store_true", help="grava as mudancas (default: modo seco)")
    ap.add_argument("--relatorio", type=Path, default=None, help="arquivo com o antes/depois de cada linha alterada")
    ap.add_argument("--somente", nargs="*", default=None, help="limita a estes caminhos")
    args = ap.parse_args()

    raiz = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"],
                               capture_output=True, text=True, check=True).stdout.strip())
    versionados = subprocess.run(["git", "ls-files"], capture_output=True, text=True,
                                 check=True, cwd=raiz).stdout.split("\n")
    alvos = [a for a in versionados if a.strip() and a not in AUTOEXCLUIDOS]
    if args.somente:
        alvos = [a for a in alvos if any(a.startswith(s) for s in args.somente)]

    contador: Counter = Counter()
    suspeitas: list[str] = []
    manual: list[str] = []
    linhas_rel: list[str] = []
    tocados = 0

    for rel in alvos:
        p = raiz / rel
        if p.suffix.lower() not in EXTENSOES or not p.is_file():
            continue
        try:
            original = io.open(p, encoding="utf-8", newline="").read()
        except (UnicodeDecodeError, OSError):
            continue
        if EM not in original and EN not in original:
            continue
        crlf = "\r\n" in original
        base = original.replace("\r\n", "\n")
        novo = transforma(base, contador, manual, rel)
        if novo == base:
            continue

        # Compara por CONTAGEM, nao por posicao: os indices se deslocam com a
        # troca, e comparar posicao acusaria `::` de pytest e `ex.:` que ja
        # existiam antes. So interessa a sequencia que APARECEU.
        for seq in SUSPEITAS:
            delta = novo.count(seq) - base.count(seq)
            if delta > 0:
                for m in re.finditer(re.escape(seq), novo):
                    ini = novo.rfind("\n", 0, m.start()) + 1
                    fim = novo.find("\n", m.start())
                    linha = novo[ini:fim if fim > 0 else None].strip()
                    if seq in linha and linha not in "\n".join(base.split("\n")):
                        suspeitas.append(f"{rel}: {seq!r} em: {linha[:150]}")
                        delta -= 1
                        if delta <= 0:
                            break
        tocados += 1
        antes_l, depois_l = base.split("\n"), novo.split("\n")
        if len(antes_l) == len(depois_l):
            for i, (a, d) in enumerate(zip(antes_l, depois_l, strict=False), 1):
                if a != d:
                    linhas_rel += [f"{rel}:{i}", f"  - {a}", f"  + {d}", ""]
        else:
            linhas_rel += [f"{rel}: (numero de linhas mudou, revisar no git diff)", ""]
        if args.aplicar:
            io.open(p, "w", encoding="utf-8", newline="").write(
                novo.replace("\n", "\r\n") if crlf else novo)

    print(f"arquivos alterados: {tocados}   modo: {'APLICADO' if args.aplicar else 'seco'}")
    for nome, n in sorted(contador.items()):
        print(f"  {n:5d}  {nome}")
    if suspeitas:
        print(f"\nPONTUACAO SUSPEITA introduzida ({len(suspeitas)}), revisar antes de aplicar:")
        for s in suspeitas[:40]:
            print("   ", s)
    if manual:
        print(f"\nbalde manual ({len(manual)} ocorrencias sem espaco de um dos lados):")
        for m in manual:
            print("   ", m)
    if args.relatorio:
        args.relatorio.write_text("\n".join(linhas_rel), encoding="utf-8")
        print(f"\nrelatorio linha a linha: {args.relatorio}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
