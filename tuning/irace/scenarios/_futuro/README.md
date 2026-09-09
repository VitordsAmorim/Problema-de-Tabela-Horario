# Cenários de irace estacionados

Cenários **prontos, porém fora da campanha atual**. Não são código morto: estão
aqui para não poluir o fluxo de trabalho corrente e para que a decisão de
adiá-los fique registrada, com data e motivo.

Diferença em relação a `legacy/` (na raiz do projeto): `legacy/` guarda o que foi
*abandonado* após uma decisão metodológica; `_futuro/` guarda o que está apenas
*adiado*. O que está aqui deve voltar a funcionar sem reescrita.

---

## `alns_sbpo/`: estacionado em 12/08/2026

**Motivo:** a campanha de sintonia começa pelo ALNS proposto. O comparativo com
o ALNS-SBPO fica para depois de o pipeline de irace estar validado.

**ATUALIZAÇÃO (12/08/2026, mesmo dia):** o ALNS-SBPO foi também **desvinculado
da produção**, a pedido. `SOLVERS["alns_sbpo"]` saiu do registro em
`timetable/solver/base.py`, e `variante = "sbpo"`/`"ambos"` passaram a falhar
com erro explícito no `cli.py` e no `runner.py`. Reativar o cenário de irace
**não basta**: é preciso reativar o registro primeiro (passo 0 abaixo).

**O que NÃO foi apagado** (caminhos conferidos em 09/09/2026; tudo migrou de
`timetable/` para `legacy/` desde a redação original):

- `legacy/solvers/alns_sbpo.py`: intacto;
- `PARAMETROS_ALNS_SBPO`: intacto, hoje em `legacy/`, não mais em
  `timetable/solver/config.py`;
- `solver_alns_sbpo` em `legacy/solvers/base.py`: intacto, fora do registro;
- o suporte a `--solver alns_sbpo` no `target_runner.py` **não existe mais**:
  em 09/09/2026 `grep -rn alns_sbpo tuning/ --include='*.py'` não devolve nada.
  Reativar o cenário exige reintroduzir o solver no pacote e o suporte no
  target runner, não apenas reativar o registro.

**Para reativar:**

```bash
# 0. religar o solver na produção (ver o bloco "ALNS-SBPO desvinculado"
#    em timetable/solver/base.py) e reverter os bloqueios marcados com
#    "SBPO desvinculado (2026-08-12)" em cli.py e experiments/runner.py.
#    Remover também tests/test_solver_interface.py::test_alns_sbpo_permanece_desvinculado.

# 1. devolver o cenário de irace
mv tuning/irace/scenarios/_futuro/alns_sbpo tuning/irace/scenarios/alns_sbpo
sed -i 's#scenarios/_futuro/alns_sbpo/#scenarios/alns_sbpo/#g' \
    tuning/irace/scenarios/alns_sbpo/scenario.txt
mkdir -p outputs/tuning/irace/alns_sbpo
bash tuning/irace/bin/run_irace.sh alns_sbpo --check
```

**Pendência conhecida ao reativar:** o cenário não tem `forbidden.txt` (o do
ALNS proposto não se aplica, os nomes dos parâmetros são outros). Convém
verificar se `temperatura_final < temperatura_inicial` precisa virar restrição
explícita antes de gastar orçamento.

**Lembrete metodológico:** quando o comparativo entre as duas metaheurísticas
for para a dissertação, o baseline precisa ser sintonizado com o mesmo orçamento
e as mesmas instâncias do proposto. Comparar "proposto sintonizado" contra
"SBPO com os parâmetros da Tabela 2 do artigo", calibrados para roteamento
florestal, não para timetabling, é comparação enviesada.
