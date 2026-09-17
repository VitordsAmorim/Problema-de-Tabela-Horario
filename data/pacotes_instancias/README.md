# Pacotes de construção das instâncias

Cada subpasta `ufes/VIX_AAAAS` reúne o pacote de construção e a linhagem da
instância homônima em `data/instances/ufes/`: fontes originais, dados derivados,
manifesto de procedência, decisões de modelagem e a grade UFES projetada na
malha do solver.

Esses arquivos são entradas institucionais, não resultados descartáveis do
ALNS. Preservar seus bytes e hashes. Um documento original nunca deve ser
substituído silenciosamente por uma versão obtida depois no mesmo link.

Estrutura esperada:

```text
VIX_AAAAS/
├── README.md
├── manifesto_fontes.json
├── referencia_ufes.csv
├── fontes_originais/
│   ├── grades/
│   └── ofertas_departamentos/
└── dados_derivados/
```

`referencia_ufes.csv` representa a grade institucional projetada em aulas
atômicas do modelo. Ela é usada para validação e comparação com o solver; não é
uma solução produzida pelo ALNS.

## Estado atual

Revisão documental de 17/09/2026; contagens conferidas nos cabeçalhos das instâncias.
Os quatro pacotes permanecem fora da campanha vigente de treino/teste.
Validação estrutural não substitui confirmação institucional das premissas.

- `VIX_20251`: instância, derivados e referência projetada gerados; validação
  estrutural aprovada. Dez ofertas HID/DEA e EPR foram imputadas conforme as
  decisões do autor e estão auditadas no diagnóstico. Os perfis sintéticos de
  `EC_1`, `EC_2`, `EC_4` e `EC_6` ainda requerem avaliação.
- `VIX_20252`: instância, derivados e referência projetada gerados sem
  imputação de quantidade; validação estrutural aprovada. `ELE16013` foi
  conciliada como `INF16013`. Os perfis sintéticos de `CC_3`, `EC_3`, `EC_5`
  e `EC_7` ainda requerem avaliação.
- `VIX_20261`: instância, derivados e referência projetada gerados; validação
  estrutural aprovada após a correção das maiores salas para 55 lugares. A
  composição dos perfis `EC_4A/B` e `EC_6A/B` aguarda confirmação da UFES.
- `VIX_20262`: pacote operacional da oferta conjunta de CC e EC; validação
  estrutural aprovada. Perfis sintéticos e tipos sem indicação inequívoca ainda
  precisam de confirmação, conforme o guia de dados.

## Pendências de modelagem em aberto

As pendências de perfis abaixo não correspondem a arquivos ausentes ou erros do
validador. Elas surgem porque as grades colocam componentes distintos no mesmo
horário sem identificar explicitamente quais grupos de alunos cursam cada
componente:

1. `VIX_20251`: confirmar a composição dos perfis sintéticos `EC_1A/B`,
   `EC_2A/B`, `EC_4A/B` e `EC_6A/B`.
2. `VIX_20252`: confirmar a composição dos perfis sintéticos `CC_3A/B`,
   `EC_3A/B`, `EC_5A/B` e `EC_7A/B`.
3. `VIX_20261`: confirmar os perfis sintéticos `EC_4A/B` e `EC_6A/B`.
4. `VIX_20262`: confirmar os perfis dos períodos `CC_3`, `EC_3`, `EC_4` e `EC_7`.

Até essas confirmações, as instâncias permanecem estruturalmente válidas,
mas devem ser tratadas como preliminares e não congeladas para uma nova
campanha experimental.

Por orientação de professores da UFES, `Sala104`, `Sala108`, `Sala201`,
`Sala204`, `Sala207` e `Sala208` têm capacidade 55 nas instâncias VIX novas.
A regra vale para `VIX_20251`, `VIX_20252`, `VIX_20261` e `VIX_20262`. As
entradas experimentais congeladas `VIX_20232` e `VIX_20241`
não foram sobrescritas.

SHA-256 da referência operacional existente:

- `ufes/VIX_20251/referencia_ufes.csv`:
  `d5efcdaa531e120421eedb003ffd90fb6434b89cb75d1cb1f2445ff7a6a65366`.
- `ufes/VIX_20252/referencia_ufes.csv`:
  `666994595591545d814b1f4895e7f86bee7d18c0a1b66ee703a740a296c86db5`.
- `ufes/VIX_20261/referencia_ufes.csv`:
  `4c724a99c9d133393bd95d8ee03e9d8d6e21271c7d41ad537c2185b7814845ea`.
- `ufes/VIX_20262/referencia_ufes.csv`:
  `80e5f4c490cb7c476ba66a9713d65f3f69c9faead57eb510e1b2d8f554972ff3`.

Detalhes institucionais estão no [guia de dados](../../docs/DADOS_E_REFERENCIAS.md).
Procedência de cada semestre: [2025/1](ufes/VIX_20251/README.md),
[2025/2](ufes/VIX_20252/README.md), [2026/1](ufes/VIX_20261/README.md) e
[2026/2](ufes/VIX_20262/README.md).

Os manifestos preservam os caminhos registrados na preparação original. A reorganização
moveu os pacotes para `ufes/` sem reescrever fontes, derivados ou manifestos.
