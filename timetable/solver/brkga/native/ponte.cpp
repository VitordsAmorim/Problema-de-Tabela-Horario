#include <cstring>
#include <exception>
#include "fitness.h"
#include "BRKGA.h"
#include "MTRand.h"

#ifdef _WIN32
#define EXPORTAR extern "C" __declspec(dllexport)
#else
#define EXPORTAR extern "C"
#endif

using Avaliar = int (*)(const double*, unsigned, unsigned, AvaliacaoC*);
using Registrar = int (*)(unsigned, const AvaliacaoC*, unsigned);
struct Interrompida {};

// Delega a avaliacao ao Python, mantendo a evolucao populacional na API C++.
struct DecodificadorPonte {
    Avaliar avaliar;
    const unsigned* geracao;
    // Callback nao zero encerra a busca, inclusive quando o prazo se esgota.
    Fitness decode(const std::vector<double>& cromossomo) const {
        Fitness f;
        f.cromossomo = cromossomo;
        if (avaliar(cromossomo.data(), cromossomo.size(), *geracao, &f.valor)) {
            throw Interrompida();
        }
        return f;
    }
};

// Nenhuma exceção cruza a fronteira C. OpenMP deliberadamente desabilitado.
// Retornos: 0 = concluida; 1 = interrompida; 2/3 = erro conhecido/desconhecido.
EXPORTAR int executar_brkga(unsigned n, unsigned p, double pe, double pm, double rho,
                           unsigned seed, unsigned geracoes, unsigned por_tempo,
                           Avaliar avaliar, Registrar registrar, char* erro, unsigned capacidade) {
    try {
        unsigned geracao = 0;
        DecodificadorPonte decoder{avaliar, &geracao};
        MTRand rng(seed);
        BRKGA<DecodificadorPonte, MTRand> algoritmo(n, p, pe, pm, rho, decoder, rng, 1, 1);
        // Registra apenas populacoes completas, incluindo a populacao inicial.
        auto registrar_populacao = [&]() {
            std::vector<AvaliacaoC> valores;
            for (unsigned i = 0; i < p; ++i) {
                valores.push_back(algoritmo.getPopulation().getFitness(i).valor);
            }
            if (registrar(geracao, valores.data(), p)) { throw Interrompida(); }
        };
        registrar_populacao();
        while (por_tempo || geracao < geracoes) {
            ++geracao;
            algoritmo.evolve();
            registrar_populacao();
        }
        return 0;
    } catch (const Interrompida&) {
        return 1;
    } catch (const std::exception& e) {
        if (capacidade) {
            std::strncpy(erro, e.what(), capacidade - 1);
            erro[capacidade - 1] = '\0';
        }
        return 2;
    } catch (...) {
        return 3;
    }
}
