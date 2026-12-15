"""UI-objeto do ARA 922: usina em corte — parede de tijolos, turbinas
girando, medidores de latão com agulha e o tanque-bateria. Sem CDN."""
from __future__ import annotations

from .core import demo, fmt


def pagina_html() -> str:
    d = demo()
    b, bat, emi = d["balanco"], d["bateria"], d["emissoes"]
    barras = "".join(
        f'<div class="coluna" title="{h.hora}h saldo {h.saldo_kw:+.0f} kW">'
        f'<div class="barra {"pos" if h.saldo_kw >= 0 else "neg"}" '
        f'style="height:{abs(h.saldo_kw) / 3.2:.0f}px"></div><span>{h.hora}</span></div>'
        for h in b.horas
    )
    # agulha do medidor de autossuficiência: -80deg (0%) .. +80deg (100%)
    angulo = -80 + 1.6 * b.autossuficiencia_pct
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 922 — Energia</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family: Georgia, "Times New Roman", serif; color:#173f3a;
    background: linear-gradient(#0f2e2a, #173f3a 220px, #122b27); padding:28px 16px 44px; }}
  .usina {{ max-width:980px; margin:0 auto; background:
      repeating-linear-gradient(0deg, transparent 0 26px, rgba(120,72,50,.35) 26px 28px),
      repeating-linear-gradient(90deg, transparent 0 58px, rgba(120,72,50,.35) 58px 60px),
      #f6f0dd;
    border:4px solid #6e5132; box-shadow:0 20px 44px rgba(0,0,0,.5); padding:24px 28px 28px; }}
  .placa {{ float:right; background:#c98a2d; color:#2b1d08; border:2px solid #8a5f1c;
    padding:5px 12px; font-variant:small-caps; letter-spacing:.14em; font-size:13px; }}
  h1 {{ margin:0; font-size:34px; }}
  .sub {{ margin:4px 0 18px; color:#5d6a58; font-style:italic; max-width:640px; }}
  .corte {{ display:grid; grid-template-columns:1fr 1fr 1fr; gap:18px; }}
  .sala {{ border:2.5px solid #8a5f1c; background:rgba(255,252,240,.72); padding:14px; text-align:center; }}
  .sala h2 {{ margin:0 0 8px; font-size:15px; font-variant:small-caps; letter-spacing:.12em; color:#8a5f1c; }}
  .turbina {{ width:104px; height:104px; margin:2px auto; animation:girar 7s linear infinite; }}
  .turbina.lenta {{ animation-duration:13s; animation-direction:reverse; }}
  @keyframes girar {{ to {{ transform:rotate(360deg); }} }}
  .medidor {{ width:150px; height:96px; margin:0 auto; }}
  .valor {{ font-size:21px; margin:4px 0 0; }}
  .rotulo {{ color:#5d6a58; font-size:13.5px; margin:2px 0 0; }}
  .tanque {{ width:74px; height:118px; border:3px solid #6e5132; border-radius:8px; margin:0 auto;
    position:relative; overflow:hidden; background:#e9e2c9; }}
  #nivel {{ position:absolute; left:0; right:0; bottom:0; background:linear-gradient(#e0aa4e,#c98a2d); height:50%; transition:height .5s; }}
  .painel {{ display:flex; flex-wrap:wrap; gap:14px; align-items:end; margin:20px 0 4px;
    border-top:2px dashed #b3a67f; padding-top:16px; }}
  label {{ font-variant:small-caps; letter-spacing:.08em; font-size:13px; display:grid; gap:4px; }}
  input {{ font:inherit; padding:7px 10px; width:150px; background:#fffdf2; border:1.5px solid #6e5132; }}
  button {{ font:inherit; padding:8px 16px; background:#173f3a; color:#f6f0dd; border:0; cursor:pointer;
    font-variant:small-caps; letter-spacing:.08em; }}
  button:hover {{ background:#c98a2d; color:#2b1d08; }}
  #resultado {{ font-size:17.5px; min-height:26px; margin:10px 0 0; }}
  .saldos {{ display:flex; align-items:flex-end; gap:3px; height:130px; margin-top:22px;
    border-bottom:2px solid #8a5f1c; }}
  .coluna {{ flex:1; display:flex; flex-direction:column; align-items:center; justify-content:flex-end; height:100%; }}
  .barra {{ width:78%; }} .barra.pos {{ background:#c98a2d; }} .barra.neg {{ background:#a03d2a; }}
  .coluna span {{ font-size:10.5px; color:#5d6a58; margin-top:3px; }}
  .nota {{ color:#6b6250; font-size:13.5px; margin-top:14px; }}
  @media (max-width:720px) {{ .corte {{ grid-template-columns:1fr; }} }}
</style>
</head>
<body>
<div class="usina">
  <div class="placa">simulação rotulada</div>
  <h1>ARA 922 · Energia</h1>
  <p class="sub">Usina em corte: curvas de carga e geração de um dia <b>sintético de
  exemplo</b>, bateria simulada e emissões com fatores declarados. Sem rede real,
  sem medição ao vivo — traga seu CSV para o CLI.</p>
  <div class="corte">
    <div class="sala">
      <h2>Sala das turbinas</h2>
      <svg class="turbina" viewBox="0 0 100 100"><g fill="#c98a2d" stroke="#8a5f1c" stroke-width="2">
        <path d="M50 50 L50 6 Q64 22 56 44 Z"/><path d="M50 50 L88 72 Q68 76 55 58 Z"/>
        <path d="M50 50 L12 72 Q32 76 45 58 Z"/></g><circle cx="50" cy="50" r="8" fill="#173f3a"/></svg>
      <p class="valor">{fmt(b.geracao_kwh, 0)} kWh</p>
      <p class="rotulo">geração local do dia (solar {fmt(b.por_fonte_kwh['solar'], 0)} ·
      eólica {fmt(b.por_fonte_kwh['eolica'], 0)} · hidro {fmt(b.por_fonte_kwh['hidro'], 0)})</p>
    </div>
    <div class="sala">
      <h2>Medidor de latão</h2>
      <svg class="medidor" viewBox="0 0 150 96">
        <path d="M12 88 A66 66 0 0 1 138 88" fill="#fff8e2" stroke="#8a5f1c" stroke-width="4"/>
        <g stroke="#8a5f1c" stroke-width="2">
          <line x1="20" y1="82" x2="30" y2="76"/><line x1="75" y1="24" x2="75" y2="36"/>
          <line x1="130" y1="82" x2="120" y2="76"/></g>
        <line x1="75" y1="88" x2="75" y2="34" stroke="#a03d2a" stroke-width="4"
          transform="rotate({angulo:.1f} 75 88)"/>
        <circle cx="75" cy="88" r="6" fill="#8a5f1c"/>
      </svg>
      <p class="valor">{fmt(b.autossuficiencia_pct)}%</p>
      <p class="rotulo">autossuficiência horária · pico de carga {fmt(b.pico_carga.carga_kw, 0)} kW às {b.pico_carga.hora}h</p>
    </div>
    <div class="sala">
      <h2>Tanque-bateria</h2>
      <div class="tanque"><div id="nivel"></div></div>
      <p class="valor" id="soc">{fmt(bat.soc_final_kwh)} kWh</p>
      <p class="rotulo">SOC final da bateria simulada de {fmt(bat.capacidade_kwh, 0)} kWh</p>
    </div>
  </div>
  <div class="painel">
    <label>Capacidade da bateria (kWh) <input id="capacidade" type="number" value="600" min="10" step="10"></label>
    <label>SOC inicial (%) <input id="soc-inicial" type="number" value="50" min="0" max="100"></label>
    <button id="simular" type="button">Simular o dia</button>
  </div>
  <p id="resultado">Demo: bateria de 600 kWh entregou {fmt(bat.descarregado_kwh)} kWh e o
  déficit restante foi {fmt(bat.deficit_restante_kwh)} kWh · emissões {fmt(emi.total_kg)} kg CO2
  (evitado {fmt(emi.evitado_kg)} kg vs. tudo da rede).</p>
  <div class="saldos" aria-label="Saldo horário em kW: dourado excedente, vermelho déficit">{barras}</div>
  <p class="nota">Saldo por hora (kW): dourado = excedente, vermelho = déficit. Fatores declarados:
  solar 45 · eólica 11 · hidro 24 · rede 420 gCO2/kWh. Tudo em 127.0.0.1:9220, nada sai da máquina.</p>
</div>
<script>
  async function simular() {{
    const capacidade = Number(document.getElementById("capacidade").value);
    const socInicial = Number(document.getElementById("soc-inicial").value);
    const r = await fetch("/api/simular", {{ method: "POST",
      headers: {{"Content-Type": "application/json"}},
      body: JSON.stringify({{ capacidade_kwh: capacidade, soc_inicial_pct: socInicial }}) }});
    const dados = await r.json();
    const saida = document.getElementById("resultado");
    if (!r.ok) {{ saida.textContent = "Erro: " + (dados.erro || r.status); return; }}
    const n = (v) => v.toFixed(1).replace(".", ",");
    document.getElementById("nivel").style.height =
      Math.max(0, Math.min(100, 100 * dados.soc_final_kwh / dados.capacidade_kwh)) + "%";
    document.getElementById("soc").textContent = n(dados.soc_final_kwh) + " kWh";
    saida.textContent = "Bateria de " + capacidade + " kWh: carregou " + n(dados.carregado_kwh) +
      " kWh, entregou " + n(dados.descarregado_kwh) + " kWh, déficit restante " +
      n(dados.deficit_restante_kwh) + " kWh, excedente descartado " +
      n(dados.excedente_descartado_kwh) + " kWh.";
  }}
  document.getElementById("simular").addEventListener("click", simular);
</script>
</body>
</html>
"""
