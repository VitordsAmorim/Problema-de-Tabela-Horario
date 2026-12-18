"""Fechamento verificável de estudos e estudos de operadores, sem executar buscas."""
import csv
import hashlib
import io
import json
import math
import shutil
import stat
import statistics
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile

from timetable.core.caminhos import caminho_projeto
from timetable.experiments.artefatos import sha256_arquivo
from timetable.experiments.catalogo import CLASSES, caminho_output, validar_grupo
from timetable.experiments.registros import ler_registro, listar_registros

RAIZ = Path(__file__).resolve().parents[2]
IGNORADOS = {"__pycache__", ".pytest_cache", "node_modules"}


def ler(path):
    path = Path(path)
    if not path.exists():
        from timetable.experiments.irace_colecao import METADADOS, ler_metadado, tem_colecao

        if path.name in METADADOS and tem_colecao(path.parent):
            return ler_metadado(path)
        if path.name == "melhor.json":
            from timetable.experiments.iniciais import resolver_inicial
            path = resolver_inicial(path)
        else:
            return ler_registro(path)
    def invalido(valor):
        raise ValueError(f"Número não finito no JSON: {valor}")
    registro = json.loads(Path(path).read_text(encoding="utf-8-sig"), parse_constant=invalido)
    if isinstance(registro, dict) and registro.get("tipo") in {
            "execucao_alns", "referencia_execucao"}:
        return ler_registro(path)
    return registro


def digest(data):
    return hashlib.sha256(data).hexdigest()


def arquivos(pasta):
    """Não seguir links nem empacotar dependências/caches."""
    for path in sorted(pasta.iterdir()):
        if path.name in IGNORADOS:
            continue
        reparse = getattr(path.lstat(), "st_file_attributes", 0) & getattr(
            stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
        if path.is_symlink() or reparse:
            raise ValueError(f"Link não permitido na campanha: {path}")
        if path.is_dir():
            yield from arquivos(path)
        elif path.is_file():
            yield path


def inventario(pasta):
    return {p.relative_to(pasta).as_posix(): sha256_arquivo(p) for p in arquivos(pasta)}


def _fontes(pasta, manifesto):
    from timetable.experiments.revisoes import fontes_campanha
    fontes = fontes_campanha(pasta, manifesto)
    if "codigo" in manifesto or not (pasta / "fontes.zip").exists():
        # ZIPs históricos podem ser retirados sem reescrever o manifesto original.
        # Nesse caso verificam-se os bytes remanescentes, não o hash do ZIP ausente.
        for nome, esperado in manifesto["hashes"].items():
            rel = PurePosixPath(nome)
            if rel.is_absolute() or ".." in rel.parts or "\\" in nome or ":" in nome:
                raise ValueError("Caminho inseguro no snapshot")
            if sha256_arquivo(fontes / nome) != esperado:
                raise ValueError(f"Fonte de trabalho divergente: {nome}")
        if "codigo" not in manifesto and set(inventario(fontes)) != set(manifesto["hashes"]):
            raise ValueError("Fontes não previstas no manifesto histórico")
        return
    zip_path = pasta / "fontes.zip"
    if sha256_arquivo(zip_path) != manifesto["fontes_zip_sha256"]:
        raise ValueError("Hash de fontes.zip divergente.")
    with ZipFile(zip_path) as z:
        nomes = z.namelist()
        if len(nomes) != len(set(nomes)) or set(nomes) != set(manifesto["hashes"]):
            raise ValueError("Inventário de fontes.zip diverge do manifesto.")
        for nome in nomes:
            rel = PurePosixPath(nome)
            if rel.is_absolute() or ".." in rel.parts or "\\" in nome or ":" in nome:
                raise ValueError("Caminho inseguro no snapshot.")
            esperado = manifesto["hashes"][nome]
            if digest(z.read(nome)) != esperado:
                raise ValueError(f"Fonte arquivada divergente: {nome}")
            if sha256_arquivo(pasta / "fontes" / nome) != esperado:
                raise ValueError(f"Fonte de trabalho divergente: {nome}")
    extras = set(inventario(pasta / "fontes")) - set(nomes)
    if extras:
        raise ValueError(f"Fontes não previstas: {sorted(extras)}")


def _plano(manifesto):
    if "rodadas_previstas" in manifesto:
        plano = manifesto["rodadas_previstas"]
    elif "tarefas" in manifesto:
        plano = [{"instancia": Path(t["instancia"]).stem,
                  "run_id": f"{t['configuracao']}_seed{t['semente']}",
                  "seed": t["semente"], "iters": t["iters"],
                  "configuracao": t["configuracao"],
                  **({"destroy": t["destroy"], "repair": t["repair"],
                      "tipo": t["tipo"], "overrides": t["overrides"]}
                     if "destroy" in t else {})} for t in manifesto["tarefas"]]
    else:
        raise ValueError("Manifesto antigo sem matriz prevista; não inferir completude do resumo.")
    chaves = [(t["instancia"], t["run_id"]) for t in plano]
    if not plano or len(set(chaves)) != len(chaves):
        raise ValueError("Matriz prevista vazia ou duplicada.")
    return dict(zip(chaves, plano, strict=False))


# O interpretador isolado importa a versão CONGELADA, nunca a avaliação do checkout.
# Somente leitura: -B impede a criação de pycache; não há execução de construtivos/ALNS.
REAVALIAR = r'''
import json, sys
from pathlib import Path
from dataclasses import asdict
raiz = Path(sys.argv[1])
fontes = Path(sys.argv[2]) if len(sys.argv) > 2 else raiz / "fontes"
sys.path.insert(0, str(fontes))
from timetable.experiments.pipeline import montar_contexto
from timetable.experiments.artefatos import restaurar_solucao
for item in json.load(sys.stdin):
    r = item.get("registro")
    if r is None:
        r = json.loads((raiz / item["arquivo"]).read_text(encoding="utf-8"))
    inst = fontes / "data/instances" / Path(r["instancia"]).name
    if not inst.exists():
        inst = fontes / "data/instances/ufes" / Path(r["instancia"]).name
    ctx = montar_contexto(inst, pesos_soft=r["configuracao"]["pesos_soft"])
    for lado in ("antes", "depois"):
        sol = restaurar_solucao(r[lado]["solucao"], ctx)
        atual = asdict(ctx.avaliador.avaliar(sol))
        for campo in ("objetivo", "soft_custos", "soft_penalidades", "hard_ok", "stats"):
            if atual[campo] != r[lado]["avaliacao"][campo]:
                raise ValueError(f"{item['arquivo']}: {lado}.{campo} diverge da reavaliação")
print("REAVALIACAO_OK")
'''


def validar(pasta):
    from timetable.experiments.revisoes import fontes_campanha
    if not (pasta / "execucao.json").exists():
        raise ValueError("Campanha sem estado de execução verificável (antiga/irace). "
                         "Preserve-a; este fechamento exige o protocolo novo de estudo/estudo fatorial.")
    estado = ler(pasta / "execucao.json")
    if estado.get("estado") != "concluida":
        raise ValueError("Campanha em execução ou com falha; fechamento recusado.")
    m = ler(pasta / "manifesto.json")
    plano = _plano(m)
    _fontes(pasta, m)
    fontes = fontes_campanha(pasta, m)
    if sha256_arquivo(caminho_projeto("config/pesos_soft.toml", raiz=fontes)) != m["perfil_pesos"]["sha256"]:
        raise ValueError("Perfil de pesos difere do manifesto.")
    encontrados = {}
    for path in listar_registros(pasta / "outputs/execucoes"):
        r = ler(path)
        chave = (Path(r["instancia"]).stem, r["run_id"])
        if chave in encontrados or chave not in plano:
            raise ValueError(f"Rodada duplicada ou não prevista: {chave}")
        t = plano[chave]
        if m.get("metodo") == "fatorial_completo_destroy_x_repair":
            esperados = dict(t["overrides"])
            esperados.update(iters=t["iters"], max_iters_sem_melhoria=t["iters"] + 1,
                             selecao_operador="selecao_reativa",
                             tempo_max_s=m["teto_tempo_s"])
            if t["tipo"] == "par":
                esperados.update(destroy_ops_ativos=[t["destroy"]],
                                 repair_ops_ativos=[t["repair"]])
            if any(r["parametros_alns"].get(k) != v for k, v in esperados.items()):
                raise ValueError(f"Parâmetros do estudo fatorial divergentes: {chave}")
        o = r["orcamento"]
        if (r.get("tipo") != "execucao_alns" or r.get("execucao_status") != "concluida"
                or r["seed_alns"] != t["seed"] or not o["orcamento_completo"]
                or o["iteracoes_executadas"] != t["iters"]
                or o["iteracoes_solicitadas"] != t["iters"]):
            raise ValueError(f"Rodada incompleta ou orçamento/semente divergente: {chave}")
        if (not r["depois"]["avaliacao"]["hard_ok"]
                or r["depois"]["avaliacao"]["violacoes_hard"]):
            raise ValueError(f"Solução final não factível: {chave}")
        inst = caminho_projeto(
            "data/instances/" + Path(r["instancia"]).name, raiz=fontes)
        if sha256_arquivo(inst) != r["instancia_sha256"]:
            raise ValueError(f"Instância divergente: {chave}")
        for nome, hash_fonte in r["configuracao"]["fontes_sha256"].items():
            if m["hashes"].get(nome) != hash_fonte:
                raise ValueError(f"Código da rodada difere do snapshot: {nome}")
        inicial = pasta / "construtivos" / chave[0] / "melhor.json"
        if not inicial.exists() and not (pasta / "construtivos/manifesto.json").exists():
            inicial = pasta / "fontes/iniciais" / chave[0] / "melhor.json"
        if sha256_arquivo(inicial) != r["construcao"]["arquivo_sha256"]:
            raise ValueError(f"Inicial divergente: {chave}")
        ini = ler(inicial)
        if ini["melhor"]["solucao"]["alocacoes"] != r["antes"]["solucao"]["alocacoes"]:
            raise ValueError(f"A rodada não parte da inicial declarada: {chave}")
        if (r["antes"]["solucao"].get("professores_fixos")
                != r["depois"]["solucao"].get("professores_fixos")):
            raise ValueError(f"Referências docentes mudaram: {chave}")
        pesos = r["configuracao"]["pesos_soft"]
        if pesos != m["perfil_pesos"]["pesos_soft"] or pesos != ini["pesos_soft"]:
            raise ValueError(f"Pesos divergentes: {chave}")
        if r.get("pythonhashseed") != m.get("pythonhashseed"):
            raise ValueError(f"PYTHONHASHSEED divergente: {chave}")
        encontrados[chave] = (path, r, t)
    if set(encontrados) != set(plano):
        raise ValueError(f"Faltam {len(set(plano) - set(encontrados))} rodadas previstas.")
    itens = [{"arquivo": p.relative_to(pasta).as_posix(), "registro": r}
             for p, r, _ in encontrados.values()]
    processo = subprocess.run(
        [sys.executable, "-I", "-B", "-X", "utf8", "-c", REAVALIAR, str(pasta), str(fontes)],
        input=json.dumps(itens), text=True, encoding="utf-8", capture_output=True,
    )
    if processo.returncode or "REAVALIACAO_OK" not in processo.stdout:
        raise ValueError("Reavaliação congelada falhou:\n" + processo.stderr[-4000:])
    return list(encontrados.values())


def resumo_csv(rodadas):
    grupos = defaultdict(list)
    for _, r, t in rodadas:
        grupo = (t["instancia"], t["iters"], t.get("configuracao", "base"),
                 r["parametros_alns"].get("avaliacao_incremental", False))
        grupos[grupo].append(r)
    linhas = []
    for (inst, iters, config, inc), rs in sorted(grupos.items()):
        fos = [r["depois"]["avaliacao"]["objetivo"] for r in rs]
        tempos = [r["tempos_s"]["alns"] for r in rs]
        if any(not math.isfinite(v) for v in fos + tempos):
            raise ValueError("FO/tempo não finitos.")
        linha = {"instancia": inst, "configuracao": config, "iters": iters,
                 "incremental": inc, "n": len(rs),
                 "sementes": " ".join(str(r["seed_alns"]) for r in rs),
                 "fo_inicial_media": statistics.mean(r["antes"]["avaliacao"]["objetivo"]
                                                      for r in rs),
                 "fo_min": min(fos), "fo_media": statistics.mean(fos),
                 "fo_mediana": statistics.median(fos), "fo_max": max(fos),
                 "fo_desvio": statistics.stdev(fos) if len(fos) > 1 else "",
                 "tempo_medio_s": statistics.mean(tempos), "violacoes_duras": 0}
        # A identidade dos fatores fica legível no CSV; ids numéricos são locais.
        tarefa = next(t for _, _, t in rodadas
                      if t["instancia"] == inst and t.get("configuracao", "base") == config)
        if "destroy" in tarefa:
            linha.update(destroy=tarefa["destroy"], repair=tarefa["repair"])
        for lado in ("antes", "depois"):
            for componente in sorted(rs[0][lado]["avaliacao"]["soft_custos"]):
                linha[f"{lado}_{componente}_custo_medio"] = statistics.mean(
                    r[lado]["avaliacao"]["soft_custos"][componente] for r in rs)
        linhas.append(linha)
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=list(linhas[0]))
    writer.writeheader()
    writer.writerows(linhas)
    return out.getvalue().encode("utf-8-sig")


def conferir_pacote(path):
    """Verifica CRC, nomes únicos e todos os hashes; pode ser usado após transferência."""
    with ZipFile(path) as z:
        if z.testzip() or len(z.namelist()) != len(set(z.namelist())):
            raise ValueError("Pacote corrompido ou com nomes duplicados.")
        meta = json.loads(z.read("fechamento.json"))
        if set(z.namelist()) != set(meta["arquivos"]) | {"fechamento.json"}:
            raise ValueError("Inventário do pacote divergente.")
        for nome, sha in meta["arquivos"].items():
            rel = PurePosixPath(nome)
            if rel.is_absolute() or ".." in rel.parts or "\\" in nome or ":" in nome:
                raise ValueError("Caminho inseguro no pacote.")
            if digest(z.read(nome)) != sha:
                raise ValueError(f"Hash divergente no pacote: {nome}")
    return meta


def fechar_campanha(campanha, *, mover_originais=False, raiz=RAIZ,
                   interrompida=None, rscript="Rscript", historica=None,
                   processos_conferidos=False):
    """Fecha em ZIP; retorna (pacote, None), sem publicar um resumo externo."""
    raiz = Path(raiz).resolve()
    if historica is not None and interrompida is not None:
        raise ValueError("Escolha fechamento científico ou preservação histórica.")
    if historica is not None and (not historica.strip() or not processos_conferidos):
        raise ValueError("Acervo histórico exige motivo e --processos-conferidos.")
    original = Path(campanha)
    original = original if original.is_absolute() else raiz / original
    resolvido = caminho_output(original, raiz=raiz)
    # Após mover para a quarentena, conservar a identidade já gravada no ZIP.
    # Um alias sem destino existente não deve inventar uma campanha em andamento.
    pasta = (resolvido if resolvido.exists() else original).resolve()
    outputs = raiz / "outputs"
    if not pasta.is_relative_to(outputs) or pasta == outputs:
        raise ValueError("A campanha deve ser uma subpasta de outputs dentro deste projeto.")
    if any(pasta.is_relative_to(outputs / n) for n in ("arquivo", "results", "acervo")):
        raise ValueError("Não fechar arquivo/results como campanha.")
    partes = pasta.relative_to(outputs).parts
    nome_acervo = pasta.name
    if len(partes) == 4 and partes[0] in CLASSES:
        validar_grupo(partes[1], partes[2])
        nome_acervo = "__".join(partes[1:])
    elif len(partes) == 4 and partes[2] in CLASSES:
        validar_grupo(partes[0], "construtivo" if partes[1] == "iniciais" else partes[1])
        nome_acervo = "__".join((partes[0], partes[1], partes[3]))
    from timetable.experiments.catalogo import pasta_problema

    catalogo = ler(pasta / "catalogo.json") if (pasta / "catalogo.json").is_file() else {}
    problema = catalogo.get("problema", partes[0] if partes[0] in {"ufes", "itc"} else "ufes")
    pacote = outputs / "acervo" / pasta_problema(problema) / f"{nome_acervo}.zip"
    quarentena = raiz / "to_delete/campanhas" / nome_acervo
    if pacote.exists():
        meta = conferir_pacote(pacote)
        if meta["origem"] != str(pasta):
            raise ValueError("Nome de campanha em uso; não sobrescrever.")
        if pasta.exists() and inventario(pasta) != meta["originais"]:
            raise ValueError("A campanha mudou depois do fechamento.")
    else:
        antes = inventario(pasta)
        if {"fechamento.json", "_acervo/resumo.csv"}.intersection(antes):
            raise ValueError("Campanha contém nomes reservados do pacote; não sobrescrever.")
        adicional = (pasta / "plano.json").exists() or (
            (pasta / "manifesto.json").exists()
            and ler(pasta / "manifesto.json").get("tipo") == "campanha_irace")
        extras = {}
        if historica is not None:
            from timetable.experiments.fechamento_historico import descrever_historico

            extras, resumo = descrever_historico(
                pasta, historica, processos_conferidos=processos_conferidos)
        elif adicional:
            from timetable.experiments.fechamento_adicional import validar_adicional
            extras, resumo = validar_adicional(pasta, interrompida, rscript)
        else:
            if interrompida:
                raise ValueError("Arquivamento interrompido disponível para pilotos/irace.")
            rodadas = validar(pasta)
            resumo = resumo_csv(rodadas)
        if inventario(pasta) != antes:
            raise ValueError("Campanha mudou durante a validação.")
        # fontes.zip já contém a árvore fontes/: não empacotá-la duas vezes.
        selecionados = {n: h for n, h in antes.items()
                        if historica is not None
                        or not ((pasta / "fontes.zip").exists() and n.startswith("fontes/"))}
        # Permite recuperar o resumo sem extrair coleções v2 e seus objetos comuns.
        selecionados["_acervo/resumo.csv"] = digest(resumo)
        meta = {"versao": 2 if adicional or historica is not None else 1, "origem": str(pasta),
                "problema": pasta_problema(problema),
                "rodadas": extras.get("rodadas", 0) if adicional or historica is not None
                else len(rodadas),
                "reavaliacao": "antes/depois com fontes congelados",
                "originais": antes, "arquivos": selecionados,
                "resumo_sha256": digest(resumo), **extras}
        if extras.get("tipo") == "irace":
            meta["reavaliacao"] = "integridade, matriz de corridas e leitura dos Rdata"
        pacote.parent.mkdir(parents=True, exist_ok=True)
        temporario = pacote.with_suffix(".zip.parcial")
        with ZipFile(temporario, "x", compression=ZIP_DEFLATED, compresslevel=9) as z:
            for nome in selecionados:
                if nome == "_acervo/resumo.csv":
                    z.writestr(nome, resumo)
                else:
                    z.write(pasta / nome, nome)
            z.writestr("fechamento.json", json.dumps(meta, ensure_ascii=False, indent=2))
        conferir_pacote(temporario)
        if inventario(pasta) != antes:
            raise ValueError("Campanha mudou durante o empacotamento; parcial preservado.")
        # rename não substitui arquivo existente no Windows. Escritas são exclusivas.
        if pacote.exists():
            raise FileExistsError(pacote)
        temporario.rename(pacote)
    if mover_originais and pasta.exists():
        from timetable.experiments.acervo import restaurar
        from timetable.experiments.fechamento_historico import conferir_inatividade

        conferir_inatividade(pasta, processos_conferidos=processos_conferidos)
        if quarentena.exists():
            raise FileExistsError(f"Quarentena já existe: {quarentena}")
        # Verificação explícita dos alvos absolutos antes de mover diretório no Windows.
        if (not pasta.is_relative_to(outputs.resolve())
                or not quarentena.resolve().is_relative_to((raiz / "to_delete").resolve())):
            raise ValueError("Destino da movimentação fora da área permitida.")
        if inventario(pasta) != meta["originais"]:
            raise ValueError("Campanha mudou; originais não serão movidos.")
        with tempfile.TemporaryDirectory(prefix="timetable-restauracao-") as temporario:
            restaurar(pacote, Path(temporario) / "campanha")
        if inventario(pasta) != meta["originais"]:
            raise ValueError("Campanha mudou durante a restauração; originais preservados.")
        conferir_inatividade(pasta, processos_conferidos=processos_conferidos)
        quarentena.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(pasta), str(quarentena))
    return pacote, None
