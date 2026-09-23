"""Localização do projeto e tradução explícita dos caminhos anteriores à migração."""

from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[2]


def caminho_projeto(caminho: str | Path, *, raiz: Path = RAIZ_PROJETO) -> Path:
    """Preserva arquivos existentes, inclusive fontes congeladas de campanhas antigas.

    Só traduz caminhos conhecidos dentro da raiz indicada. Arquivos externos e
    caminhos desconhecidos continuam sujeitos ao erro normal de arquivo ausente.
    """
    path = Path(caminho)
    path = path if path.is_absolute() else raiz / path
    if path.exists():
        return path
    try:
        relativo = path.relative_to(raiz)
    except ValueError:
        return path
    partes = relativo.parts
    if len(partes) == 2 and partes[0] == "config" and path.suffix == ".toml":
        return raiz / "config/ufes" / partes[1]
    if len(partes) == 3 and partes[:2] == ("data", "instances"):
        return raiz / "data/instances/ufes" / partes[2]
    if len(partes) >= 3 and partes[:2] == ("data", "pacotes_instancias"):
        if partes[2].startswith(("VIX_", "ALG_")):
            return raiz / "data/pacotes_instancias/ufes" / Path(*partes[2:])
    return path
