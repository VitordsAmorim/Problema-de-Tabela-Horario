#pragma once
#include <cstdint>
#include <tuple>
#include <vector>

// ABI C: valores científicos separados, sem penalidade escalar ou arredondamento.
struct AvaliacaoC {
    std::uint32_t nao_factivel, violacoes, faltantes;
    double objetivo;
    std::uint64_t identidade;
};

struct Fitness {
    AvaliacaoC valor{};
    std::vector<double> cromossomo;
    bool operator<(const Fitness& outra) const {
        return std::tie(valor.nao_factivel, valor.violacoes, valor.faltantes,
                        valor.objetivo, cromossomo)
             < std::tie(outra.valor.nao_factivel, outra.valor.violacoes,
                        outra.valor.faltantes, outra.valor.objetivo, outra.cromossomo);
    }
};
