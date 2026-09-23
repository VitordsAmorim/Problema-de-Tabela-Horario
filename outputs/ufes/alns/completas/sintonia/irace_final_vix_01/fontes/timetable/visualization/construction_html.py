"""
timetable.visualization.construction_html
==========================================

Gera um arquivo HTML auto-contido com visualização passo a passo
da construção gulosa. Todos os dados ficam embutidos no HTML:
nenhuma requisição externa é feita.

Uso::

    from timetable.visualization.construction_html import gerar_html_construcao
    from pathlib import Path

    gerar_html_construcao(
        snapshots_json=Path("steps.json"),
        output_html=Path("construcao.html"),
        dias=5,
        horarios_por_dia=6,
        nome_instancia="ALG_20232",
        curriculos_dict={
            "SI_1": {"cursos": ["CALCA", "INGLES", ...]},
            ...
        },
    )
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional


def gerar_html_construcao(
    snapshots_json: Path,
    output_html: Path,
    dias: int,
    horarios_por_dia: int,
    nome_instancia: str = "",
    nome_construtivo: str = "fo_gulosa_cpp",
    curriculos_dict: Optional[Dict[str, Any]] = None,
) -> Path:
    """
    Lê o JSON de snapshots e gera um HTML navegável auto-contido.

    Teclas de navegação no HTML: ← → Home End.

    Args:
        snapshots_json: JSON gerado por SnapshotCollector.salvar_json().
        output_html: destino do HTML.
        dias: número de dias do problema.
        horarios_por_dia: número de períodos por dia.
        nome_instancia: rótulo exibido no título.
        nome_construtivo: rótulo do algoritmo.
        curriculos_dict: mapeamento ``{cur_id: {"cursos": [lista de códigos]}}``
            usado para criar uma grade por currículo. Se None, exibe uma única
            grade global.

    Returns:
        Path do HTML gerado.
    """
    data = json.loads(snapshots_json.read_text(encoding="utf-8"))
    total = len(data)
    steps_json = json.dumps(data, ensure_ascii=False)
    curriculos_json = json.dumps(curriculos_dict or {}, ensure_ascii=False)

    html = _TEMPLATE
    html = html.replace("__STEPS_JSON__", steps_json)
    html = html.replace("__CURRICULOS_JSON__", curriculos_json)
    html = html.replace("__DIAS__", str(dias))
    html = html.replace("__PERIODOS__", str(horarios_por_dia))
    html = html.replace("__INSTANCIA__", nome_instancia)
    html = html.replace("__CONSTRUTIVO__", nome_construtivo)
    html = html.replace("__TOTAL__", str(total))
    html = html.replace("__TOTAL_MINUS1__", str(max(0, total - 1)))

    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(html, encoding="utf-8")
    return output_html


# ---------------------------------------------------------------------------
# Template HTML auto-contido (sem dependências externas)
# ---------------------------------------------------------------------------

_TEMPLATE = """\
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Construção | __INSTANCIA__ | __CONSTRUTIVO__</title>
<style>
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: 'Segoe UI', Arial, sans-serif; background: #1e1e2e; color: #cdd6f4; font-size: 13px; }
h1 { font-size: 15px; color: #cba6f7; padding: 10px 16px 3px; }
#subtitle { font-size: 11px; color: #6c7086; padding: 0 16px 8px; }

/* ---- controls ---- */
#controls {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  background: #181825; padding: 7px 14px; border-bottom: 1px solid #313244;
}
#controls button {
  background: #313244; color: #cdd6f4; border: none; border-radius: 5px;
  padding: 4px 11px; cursor: pointer; font-size: 12px;
}
#controls button:hover { background: #45475a; }
#controls button:disabled { opacity: 0.35; cursor: default; }
#counter { font-size: 13px; color: #a6e3a1; min-width: 140px; text-align: center; }
#slider { flex: 1; min-width: 100px; max-width: 300px; accent-color: #cba6f7; }
#jumpTo {
  width: 56px; padding: 4px 6px; background: #313244;
  color: #cdd6f4; border: 1px solid #45475a; border-radius: 5px;
}
#progress-bar-wrap { width: 110px; background: #313244; border-radius: 3px; height: 5px; }
#progress-bar { height: 5px; background: #a6e3a1; border-radius: 3px; transition: width 0.1s; }

/* ---- main layout ---- */
#main { display: flex; height: calc(100vh - 96px); overflow: hidden; }
#grids-area {
  flex: 1; overflow-y: auto; padding: 10px 12px;
  display: grid; grid-template-columns: 1fr 1fr; gap: 10px; align-content: start;
}
#sidebar {
  width: 300px; min-width: 240px; background: #181825;
  border-left: 1px solid #313244; overflow-y: auto; padding: 10px 11px;
}

/* ---- curriculum block ---- */
.cur-block {
  background: #252538; border: 1px solid #313244; border-radius: 6px;
  padding: 6px 8px 4px;
}
.cur-header {
  font-size: 11px; font-weight: 600; color: #89b4fa;
  margin-bottom: 5px; display: flex; align-items: center; gap: 6px;
}
.cur-header .cur-id { color: #cba6f7; }
.cur-header .cur-courses { color: #585b70; font-weight: normal; font-size: 10px; }

/* ---- mini grid ---- */
.mini-grid { border-collapse: collapse; font-size: 10px; width: 100%; }
.mini-grid th {
  background: #1e1e2e; color: #585b70; padding: 2px 4px;
  border: 1px solid #313244; text-align: center; white-space: nowrap;
}
.mini-grid td { border: 1px solid #2a2a3e; padding: 2px 3px; text-align: center; vertical-align: top; }
.cell-empty    { background: #1e1e2e; }
.cell-occupied { background: #252538; }
.cell-chosen   { background: #0f2a1f; outline: 2px solid #a6e3a1; outline-offset: -2px; }
.course {
  display: inline-block; background: #313244; color: #89b4fa;
  border-radius: 2px; padding: 0 3px; margin: 1px; font-size: 9px; cursor: default;
  white-space: nowrap;
}
.course-new {
  display: inline-block; background: #74c7ec; color: #1e1e2e;
  border-radius: 2px; padding: 0 3px; margin: 1px; font-size: 9px; font-weight: bold; cursor: default;
  white-space: nowrap;
}

/* ---- não alocadas na grade ---- */
.cur-falhas {
  margin-top: 4px; min-height: 16px; font-size: 10px;
}
.not-alloc-label { color: #f38ba8; font-weight: 600; margin-right: 4px; }
.not-alloc-tag {
  display: inline-block; background: #3a1a1a; color: #f38ba8;
  border: 1px solid #f38ba8; border-radius: 3px; padding: 0 4px; margin: 1px;
  font-size: 9px; cursor: default;
}

/* ---- sidebar ---- */
.section { margin-bottom: 13px; }
.section-title {
  font-size: 10px; color: #cba6f7; text-transform: uppercase;
  letter-spacing: 0.5px; margin-bottom: 5px;
  border-bottom: 1px solid #313244; padding-bottom: 2px;
}
.kv { display: flex; justify-content: space-between; padding: 2px 0; }
.kv .key { color: #6c7086; }
.kv .val { color: #cdd6f4; font-weight: 500; }
.kv .val.hi   { color: #a6e3a1; }
.kv .val.warn { color: #fab387; }
.kv .val.red  { color: #f38ba8; }

/* sidebar failures */
#sec-failures-top {
  background: #2a1a1a; border: 1px solid #f38ba8; border-radius: 5px;
  padding: 6px 8px; margin-bottom: 12px;
}
.fail-title { font-size: 11px; color: #f38ba8; font-weight: 600; margin-bottom: 4px; }
.fail-row { font-size: 10px; color: #f38ba8; padding: 1px 0; }
.fail-none { font-size: 10px; color: #45475a; font-style: italic; }

/* remaining table */
#remaining-table { width: 100%; border-collapse: collapse; font-size: 11px; }
#remaining-table th {
  color: #585b70; text-align: left; padding: 2px 4px; border-bottom: 1px solid #313244;
}
#remaining-table td { padding: 2px 4px; border-bottom: 1px solid #1e1e2e; }
#remaining-table tbody tr:hover td { background: #252536; }
.mrv-bar-wrap { width: 52px; background: #313244; border-radius: 2px; height: 6px; display: inline-block; vertical-align: middle; }
.mrv-bar { height: 6px; background: #cba6f7; border-radius: 2px; }
</style>
</head>
<body>

<h1>Construção passo a passo &mdash; <span style="color:#89b4fa">__CONSTRUTIVO__</span></h1>
<div id="subtitle">Instância: <strong>__INSTANCIA__</strong> &nbsp;|&nbsp; __TOTAL__ passos no total</div>

<div id="controls">
  <button id="btnFirst" title="Primeiro (Home)">&#8676;</button>
  <button id="btnPrev"  title="Anterior (←)">&#8592; Ant</button>
  <span id="counter">Passo 1 / __TOTAL__</span>
  <button id="btnNext"  title="Próximo (→)">Prox &#8594;</button>
  <button id="btnLast"  title="Último (End)">&#8677;</button>
  <input type="range" id="slider" min="0" max="__TOTAL_MINUS1__" value="0" step="1">
  <input type="number" id="jumpTo" min="1" max="__TOTAL__" value="1" title="Ir para passo N">
  <button id="btnJump">Ir</button>
  <div style="flex:1"></div>
  <div id="progress-bar-wrap"><div id="progress-bar" style="width:0%"></div></div>
</div>

<div id="main">
  <div id="grids-area"><!-- populated by JS --></div>
  <div id="sidebar">
    <div id="sec-failures-top"></div>
    <div class="section" id="sec-current"></div>
    <div class="section" id="sec-candidate"></div>
    <div class="section" id="sec-stats"></div>
    <div class="section" id="sec-remaining"></div>
  </div>
</div>

<script>
const STEPS     = __STEPS_JSON__;
const CURRICULOS = __CURRICULOS_JSON__;
const DIAS      = __DIAS__;
const PERIODOS  = __PERIODOS__;
const TOTAL     = STEPS.length;
const HAS_CUR   = Object.keys(CURRICULOS).length > 0;
let current     = 0;

// ---- navigation ----
function goto(idx) {
  current = Math.max(0, Math.min(TOTAL - 1, idx));
  render(current);
}
document.getElementById('btnFirst').addEventListener('click', () => goto(0));
document.getElementById('btnPrev') .addEventListener('click', () => goto(current - 1));
document.getElementById('btnNext') .addEventListener('click', () => goto(current + 1));
document.getElementById('btnLast') .addEventListener('click', () => goto(TOTAL - 1));
document.getElementById('slider')  .addEventListener('input', e => goto(parseInt(e.target.value)));
document.getElementById('btnJump') .addEventListener('click', () => {
  const v = parseInt(document.getElementById('jumpTo').value);
  if (!isNaN(v)) goto(v - 1);
});
document.getElementById('jumpTo').addEventListener('keydown', e => {
  if (e.key === 'Enter') document.getElementById('btnJump').click();
});
document.addEventListener('keydown', e => {
  if (e.target.tagName === 'INPUT') return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowDown') goto(current + 1);
  if (e.key === 'ArrowLeft'  || e.key === 'ArrowUp')   goto(current - 1);
  if (e.key === 'Home') goto(0);
  if (e.key === 'End')  goto(TOTAL - 1);
});

// ---- helpers ----
function abbrev(s, n) { return s && s.length > n ? s.slice(0, n) : s; }

function getCurriculaForCourse(cursoCodigo) {
  const res = [];
  for (const [curId, cur] of Object.entries(CURRICULOS)) {
    if ((cur.cursos || []).includes(cursoCodigo)) res.push(curId);
  }
  return res;
}

// ---- build curriculum containers once ----
function buildContainers() {
  const area = document.getElementById('grids-area');
  if (HAS_CUR) {
    for (const [curId, cur] of Object.entries(CURRICULOS)) {
      const div = document.createElement('div');
      div.className = 'cur-block';
      div.id = `block-${curId}`;
      const courses = (cur.cursos || []).join(', ') || '-';
      div.innerHTML =
        `<div class="cur-header">` +
          `<span class="cur-id">${curId}</span>` +
          `<span class="cur-courses">${courses}</span>` +
        `</div>` +
        `<div id="grid-${curId}"></div>` +
        `<div id="falhas-${curId}" class="cur-falhas"></div>`;
      area.appendChild(div);
    }
  } else {
    // fallback: single global grid
    const div = document.createElement('div');
    div.id = 'grid-global';
    div.style.gridColumn = '1 / -1';
    area.appendChild(div);
  }
}

// ---- render mini grid for one curriculum ----
function renderMiniGrid(curId, step) {
  const chosen    = step.candidato_escolhido;
  const chosenKey = `${chosen.dia}-${chosen.horario}`;
  const chosenCurricula = step.curriculos_aula_atual || [];
  const isChosenCur = chosenCurricula.includes(curId);

  // Build aloc map filtered to this curriculum
  const alocMap = {};
  for (const al of step.alocacoes_atuais) {
    if (!(al.curriculos || []).includes(curId)) continue;
    const key = `${al.dia}-${al.horario}`;
    (alocMap[key] = alocMap[key] || []).push(al);
  }

  let html = '<table class="mini-grid"><thead><tr><th>P\\D</th>';
  for (let d = 1; d <= DIAS; d++) html += `<th>${d}</th>`;
  html += '</tr></thead><tbody>';

  for (let p = 1; p <= PERIODOS; p++) {
    html += `<tr><th>${p}</th>`;
    for (let d = 1; d <= DIAS; d++) {
      const key    = `${d}-${p}`;
      const allocs = alocMap[key] || [];
      const isChosen = isChosenCur && key === chosenKey;
      const cellClass = isChosen ? 'cell-chosen' : allocs.length ? 'cell-occupied' : 'cell-empty';

      let content = allocs.map(a =>
        `<span class="course" title="${a.id_aula} @ ${a.recurso}">${abbrev(a.codigo_curso, 7)}</span>`
      ).join('');
      if (isChosen) {
        content += `<span class="course-new" title="${step.id_aula_atual} &#8594; ${chosen.recurso}">&#8594;${abbrev(step.codigo_curso_atual, 6)}</span>`;
      }

      html += `<td class="${cellClass}">${content || '<span style="color:#2a2a3e">&#183;</span>'}</td>`;
    }
    html += '</tr>';
  }
  html += '</tbody></table>';
  document.getElementById(`grid-${curId}`).innerHTML = html;

  // Failures belonging to this curriculum
  const cur = CURRICULOS[curId] || {};
  const failsHere = (step.falhas_ate_agora || []).filter(f =>
    (cur.cursos || []).includes(f.codigo_curso)
  );
  const el = document.getElementById(`falhas-${curId}`);
  if (failsHere.length > 0) {
    el.innerHTML = '<span class="not-alloc-label">Não alocada' + (failsHere.length > 1 ? 's' : '') + ':</span>' +
      failsHere.map(f => `<span class="not-alloc-tag" title="${f.id_aula}">${f.codigo_curso}</span>`).join('');
  } else {
    el.innerHTML = '';
  }
}

// ---- render global fallback grid ----
function renderGlobalGrid(step) {
  const chosen    = step.candidato_escolhido;
  const chosenKey = `${chosen.dia}-${chosen.horario}`;
  const alocMap   = {};
  for (const al of step.alocacoes_atuais) {
    const key = `${al.dia}-${al.horario}`;
    (alocMap[key] = alocMap[key] || []).push(al);
  }

  let html = '<table class="mini-grid"><thead><tr><th>Per\\Dia</th>';
  for (let d = 1; d <= DIAS; d++) html += `<th>D${d}</th>`;
  html += '</tr></thead><tbody>';
  for (let p = 1; p <= PERIODOS; p++) {
    html += `<tr><th>P${p}</th>`;
    for (let d = 1; d <= DIAS; d++) {
      const key    = `${d}-${p}`;
      const allocs = alocMap[key] || [];
      const isChosen = key === chosenKey;
      const cellClass = isChosen ? 'cell-chosen' : allocs.length ? 'cell-occupied' : 'cell-empty';
      let content = allocs.map(a =>
        `<span class="course" title="${a.id_aula}">${abbrev(a.codigo_curso, 8)}</span>`
      ).join('');
      if (isChosen) {
        content += `<span class="course-new">&#8594;${abbrev(step.codigo_curso_atual, 7)}</span>`;
      }
      html += `<td class="${cellClass}">${content || '<span style="color:#2a2a3e">&#183;</span>'}</td>`;
    }
    html += '</tr>';
  }
  html += '</tbody></table>';
  document.getElementById('grid-global').innerHTML = html;
}

// ---- sidebar ----
function renderFailuresTop(step) {
  const el = document.getElementById('sec-failures-top');
  const f  = step.falhas_ate_agora || [];
  if (f.length === 0) {
    el.innerHTML = '<div class="fail-none">Sem falhas até agora.</div>';
  } else {
    const rows = f.map(ff =>
      `<div class="fail-row">&#10007; <strong>${ff.codigo_curso}</strong> <span style="color:#585b70">(${ff.id_aula})</span></div>`
    ).join('');
    el.innerHTML = `<div class="fail-title">Não alocadas: ${f.length}</div>${rows}`;
  }
}

function renderCurrent(step) {
  const curricStr = (step.curriculos_aula_atual || []).join(', ') || '-';
  document.getElementById('sec-current').innerHTML =
    `<div class="section-title">Aula selecionada (MRV)</div>` +
    `<div class="kv"><span class="key">ID</span><span class="val hi">${step.id_aula_atual}</span></div>` +
    `<div class="kv"><span class="key">Curso</span><span class="val">${step.codigo_curso_atual}</span></div>` +
    `<div class="kv"><span class="key">Currículos</span><span class="val" style="font-size:10px">${curricStr}</span></div>` +
    `<div class="kv"><span class="key">Domínio total</span><span class="val">${step.dominio_total_aula}</span></div>` +
    `<div class="kv"><span class="key">Candidatos válidos</span><span class="val hi">${step.candidatos_validos_count}</span></div>`;
}

function renderCandidate(step) {
  const c = step.candidato_escolhido;
  document.getElementById('sec-candidate').innerHTML =
    `<div class="section-title">Candidato escolhido</div>` +
    `<div class="kv"><span class="key">Dia</span><span class="val hi">${c.dia}</span></div>` +
    `<div class="kv"><span class="key">Período</span><span class="val hi">${c.horario}</span></div>` +
    `<div class="kv"><span class="key">Recurso</span><span class="val">${c.recurso}</span></div>` +
    `<div class="kv"><span class="key">Professor</span><span class="val">${c.professor}</span></div>`;
}

function renderStats(step) {
  const all   = step.total_alocadas + step.total_restantes + (step.falhas_ate_agora || []).length;
  const pct   = all > 0 ? (step.total_alocadas / all * 100).toFixed(0) : 0;
  const wF    = (step.falhas_ate_agora || []).length > 0 ? 'red' : '';
  document.getElementById('sec-stats').innerHTML =
    `<div class="section-title">Solução parcial</div>` +
    `<div class="kv"><span class="key">Alocadas</span><span class="val hi">${step.total_alocadas}</span></div>` +
    `<div class="kv"><span class="key">Restantes</span><span class="val">${step.total_restantes}</span></div>` +
    `<div class="kv"><span class="key">Falhas</span><span class="val ${wF}">${(step.falhas_ate_agora || []).length}</span></div>` +
    `<div class="kv"><span class="key">Progresso</span><span class="val">${pct}%</span></div>`;
}

function renderRemaining(step) {
  const el  = document.getElementById('sec-remaining');
  const rem = step.aulas_restantes || [];
  if (rem.length === 0) {
    el.innerHTML = '<div class="section-title">Fila restante (MRV)</div><div style="color:#585b70;font-size:11px">Nenhuma restante.</div>';
    return;
  }
  const maxVal = Math.max(...rem.map(a => a.opcoes_validas), 1);
  const show   = rem.slice(0, 30);
  const rows   = show.map((a, i) => {
    const w = Math.round(a.opcoes_validas / maxVal * 50);
    return `<tr>
      <td style="color:#585b70">${i+1}</td>
      <td title="${a.id_aula}" style="max-width:80px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${a.codigo_curso}</td>
      <td>
        <div class="mrv-bar-wrap"><div class="mrv-bar" style="width:${w}px"></div></div>
        <span style="margin-left:4px">${a.opcoes_validas}</span>
      </td>
    </tr>`;
  }).join('');
  const extra = rem.length > 30
    ? `<tr><td colspan="3" style="color:#585b70;font-size:10px;padding-top:3px">… mais ${rem.length - 30}</td></tr>`
    : '';
  el.innerHTML =
    `<div class="section-title">Fila restante, ${rem.length} aulas</div>` +
    `<table id="remaining-table">` +
      `<thead><tr><th>#</th><th>Curso</th><th>Opções</th></tr></thead>` +
      `<tbody>${rows}${extra}</tbody>` +
    `</table>`;
}

// ---- main render ----
function render(idx) {
  const step = STEPS[idx];
  document.getElementById('counter').textContent = `Passo ${step.iteracao} / ${TOTAL}`;
  document.getElementById('slider').value = idx;
  document.getElementById('jumpTo').value = idx + 1;
  document.getElementById('btnPrev') .disabled = idx === 0;
  document.getElementById('btnFirst').disabled = idx === 0;
  document.getElementById('btnNext') .disabled = idx === TOTAL - 1;
  document.getElementById('btnLast') .disabled = idx === TOTAL - 1;
  const pct = TOTAL > 1 ? (idx / (TOTAL - 1) * 100).toFixed(1) : 100;
  document.getElementById('progress-bar').style.width = pct + '%';

  if (HAS_CUR) {
    for (const curId of Object.keys(CURRICULOS)) renderMiniGrid(curId, step);
  } else {
    renderGlobalGrid(step);
  }

  renderFailuresTop(step);
  renderCurrent(step);
  renderCandidate(step);
  renderStats(step);
  renderRemaining(step);
}

// ---- init ----
buildContainers();
render(0);
</script>
</body>
</html>
"""
