# Referências institucionais

Estes CSVs são entradas do projeto, não resultados descartáveis do ALNS.
Foram copiados byte a byte de `outputs/referencias/solucoes/` na limpeza de 12/09/2026.
Conservar ambos: `CC_20262` registra a projeção anterior; `VIX_20262` é a referência
usada pelos consumidores operacionais atuais. Não os substituir por soluções do solver.

SHA-256 dos arquivos `referencia_ufes.csv`:

- `VIX_20262`: `80e5f4c490cb7c476ba66a9713d65f3f69c9faead57eb510e1b2d8f554972ff3`
- `CC_20262`: `ab25730f9c8cb08982bd86ce1ca52c64da0cb5cdea0940bfffb06b0048a44053`

A comparação exige avaliar a referência e a solução ALNS com a mesma instância,
regras e pesos. Detalhes institucionais estão em `docs/DADOS_E_REFERENCIAS.md`.
