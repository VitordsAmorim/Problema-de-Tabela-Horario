"""A retomada temporal do irace usa o checkpoint e conserva as avaliações em cache."""

import json
import shutil
import subprocess
import sys
import venv
from pathlib import Path

import pytest

pytestmark = pytest.mark.integracao
EXECUTOR = Path(__file__).resolve().parents[2] / "tuning/irace/comparacao/executar.R"


@pytest.mark.parametrize("checkpoint_inicial", [True, False])
def test_retomar_rodada_irace_com_resultados_parciais(
    tmp_path: Path, checkpoint_inicial: bool,
) -> None:
    rscript = shutil.which("Rscript")
    if not rscript:
        pytest.skip("Exige Rscript com irace 4.4.3")
    python = sys.executable
    prefixo = sys.prefix
    if sys.platform == "linux":
        ambiente = tmp_path / "venv com espaco"
        venv.EnvBuilder(symlinks=True).create(ambiente)
        python = str(ambiente / "bin/python")
        prefixo = str(ambiente)
    target = tmp_path / "tuning/irace/comparacao/target.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        "import sys\nfrom pathlib import Path\n"
        f"assert Path(sys.prefix).resolve() == Path({prefixo!r}).resolve(), sys.prefix\n" + """
rodada = Path(sys.argv[2])
recibo = rodada / 'cache' / sys.argv[3]
if not recibo.exists():
    if (rodada / 'interromper').exists() and len(list(recibo.parent.iterdir())) >= 33:
        sys.exit(1)
    recibo.write_text(str(float(sys.argv[-1]) + int(sys.argv[5]) % 10))
print(recibo.read_text())
print(0.01)
""",
        encoding="utf-8",
    )

    def preparar(nome: str) -> Path:
        rodada = tmp_path / nome
        (rodada / "cache").mkdir(parents=True)
        (rodada / "parameters.txt").write_text('x "" r (0,100)\n', encoding="utf-8")
        (rodada / "treino.txt").write_text("treino1\ntreino2\n", encoding="utf-8")
        (rodada / "default.txt").write_text("x\n20\n", encoding="utf-8")
        return rodada

    # O irace salva a cada 60 s; controlar só esse relógio evita depender da
    # velocidade da máquina para exercitar um checkpoint vazio e um com resultados.
    driver = tmp_path / "teste.R"
    proximo = "Inf" if checkpoint_inicial else "now"
    driver.write_text(
        f'assignInNamespace(".get_time_next_save", function(now) {proximo}, "irace")\n'
        + EXECUTOR.read_text(encoding="utf-8"), encoding="utf-8",
    )

    def executar(rodada: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [rscript, "--vanilla", str(driver), str(tmp_path), str(rodada),
             python, str(tmp_path), "100", "1001", "1", "2", "1", "1", "2",
             "0.95", "1", "0", "friedman", "2", "2"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )

    rodada = preparar("rodada com espaco")
    sentinela = rodada / "interromper"
    sentinela.touch()
    parcial = executar(rodada)
    assert parcial.returncode != 0 and "Target falhou" in parcial.stdout + parcial.stderr
    checkpoint = (rodada / "irace.Rdata").read_bytes()
    anteriores = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in (rodada / "cache").iterdir()}
    assert len(anteriores) == 33
    sentinela.unlink()
    retomada = executar(rodada)
    assert retomada.returncode == 0, retomada.stdout + retomada.stderr
    if checkpoint_inicial:
        assert "Checkpoint inicial" in retomada.stderr
    else:
        assert "Recovering from file" in retomada.stdout
    [copia] = rodada.glob("recuperacao_*.Rdata")
    assert copia.read_bytes() == checkpoint
    assert all((p.stat().st_mtime_ns, p.read_bytes()) == v for p, v in anteriores.items())

    controle = preparar("controle")
    completa = executar(controle)
    assert completa.returncode == 0, completa.stdout + completa.stderr
    for arquivo in ("elites.csv", "sementes.csv", "orcamento_irace.json"):
        assert (controle / arquivo).read_bytes() == (rodada / arquivo).read_bytes()
    assert {p.name for p in (controle / "cache").iterdir()} == {
        p.name for p in (rodada / "cache").iterdir()
    }
    assert json.loads((rodada / "orcamento_irace.json").read_bytes())["realizadas"] > 33
