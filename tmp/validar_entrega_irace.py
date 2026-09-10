from pathlib import Path
import json
from pypdf import PdfReader
import pypdfium2 as pdfium

root = Path(__file__).resolve().parents[1]
out = root / 'outputs/validacao_irace_740_20260910'
a = json.loads((out / 'outputs/execucoes/toy_UFES/antes.json').read_text(encoding='utf-8'))
b = json.loads((out / 'piloto_toy_v2/outputs/execucoes/toy_UFES/referencia_seed42.json').read_text(encoding='utf-8'))
comparacao = {}
for key in ['avaliacao', 'solucao']:
    comparacao[key] = a['depois'][key] == b['depois'][key]
ta, tb = a['alns']['trajetoria'], b['alns']['trajetoria']
comparacao['trajetoria_sem_tempo'] = all(
    ta[k] == tb[k] for k in ta if 'tempo' not in k
)
comparacao['tempos_s'] = [a['tempos_s']['alns'], b['tempos_s']['alns']]
comparacao['fo_componentes'] = b['depois']['avaliacao']['soft_custos']
comparacao['aulas_alteradas'] = b['comparacao']['aulas_alteradas']
comparacao['orcamento'] = b['orcamento']
(out / 'comparacao_referencia.json').write_text(json.dumps(comparacao, indent=2), encoding='utf-8')
print(json.dumps(comparacao, ensure_ascii=False))
assert all(comparacao[k] for k in ['avaliacao', 'solucao', 'trajetoria_sem_tempo'])
for nome, path in [
    ('dissertacao', root / 'Artigo_Dissertacao/dissertacao_mestrado/build_validacao_20260910/dissertacao-vitor_amorim.pdf'),
    ('artigo', root / 'Artigo_Dissertacao/Artigo_SBPO2026_LaTeX/build_validacao_20260910/tabela_horario.pdf'),
]:
    reader = PdfReader(path)
    doc = pdfium.PdfDocument(path)
    paginas = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if ('Domínios do cenário de sintonia' in text
                or 'Protocolo da nova sintonia' in text
                or ('alns_reativo_740' in text and 'SUMÁRIO' not in text)):
            doc[i].render(scale=1.5).to_pil().save(out / f'{nome}_{i+1}.png')
            paginas.append(i+1)
    print(nome, 'paginas totais', len(reader.pages), 'renderizadas', paginas)
