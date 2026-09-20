# Oráculo externo CB-CTT

`validator.cc` é o arquivo oficial de Andrea Schaerf e Luca Di Gaspero, versão 1.1,
obtido sem alterações em 19/09/2026 de:
https://www.eeecs.qub.ac.uk/itc2007/curriculmcourse/validator.cc

SHA-256: `994234100519ace008926c55e08ede9c638dbb5fb054b7b2cda02de468cd345a`.
Preservar os bytes. O executável é compilado em diretório temporário pelos testes,
com `g++ -include cstdlib`; o include explicita uma dependência omitida no código antigo.
O processo retorna zero mesmo para grades inviáveis: os testes comparam as oito parcelas
reportadas e rejeitam warnings, em vez de usar somente o código de saída.
