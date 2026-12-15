"""Núcleo do ARA 922 — Energia.

Curvas horárias de carga e geração (solar, eólica, hidro) lidas de CSV
local: balanço horário, bateria simulada com eficiência declarada e
emissões com fatores declarados. Os dados de exemplo são sintéticos e
rotulados; a bateria é uma simulação de brinquedo, não controla rede real.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass

# Fatores de emissão DECLARADOS do modelo (gCO2/kWh, ciclo de vida,
# valores ilustrativos de ordem de grandeza — ajuste para o seu estudo).
FATORES_GCO2_KWH = {"solar": 45.0, "eolica": 11.0, "hidro": 24.0, "rede": 420.0}
EFICIENCIA_BATERIA = 0.92  # aplicada ao carregar e ao descarregar


@dataclass
class Hora:
    hora: int
    carga_kw: float
    solar_kw: float
    eolica_kw: float
    hidro_kw: float

    @property
    def geracao_kw(self) -> float:
        return self.solar_kw + self.eolica_kw + self.hidro_kw

    @property
    def saldo_kw(self) -> float:
        """Positivo = excedente; negativo = déficit (importa da rede)."""
        return self.geracao_kw - self.carga_kw


def analisar_csv(texto: str) -> list[Hora]:
    linhas = [l for l in texto.strip().splitlines() if l.strip() and not l.startswith("#")]
    leitor = csv.DictReader(io.StringIO("\n".join(linhas)))
    esperado = ["hora", "carga_kw", "solar_kw", "eolica_kw", "hidro_kw"]
    if leitor.fieldnames != esperado:
        raise ValueError(f"cabeçalho esperado: {','.join(esperado)}")
    horas: list[Hora] = []
    for i, linha in enumerate(leitor, start=2):
        try:
            h = Hora(
                hora=int(linha["hora"]),
                carga_kw=float(linha["carga_kw"]),
                solar_kw=float(linha["solar_kw"]),
                eolica_kw=float(linha["eolica_kw"]),
                hidro_kw=float(linha["hidro_kw"]),
            )
        except (TypeError, ValueError) as e:
            raise ValueError(f"linha {i}: valor inválido ({e})") from e
        if not 0 <= h.hora <= 23 or min(h.carga_kw, h.solar_kw, h.eolica_kw, h.hidro_kw) < 0:
            raise ValueError(f"linha {i}: hora fora de 0–23 ou potência negativa")
        horas.append(h)
    if not horas:
        raise ValueError("CSV sem linhas de dados")
    return sorted(horas, key=lambda h: h.hora)


@dataclass
class Balanco:
    horas: list[Hora]
    carga_kwh: float
    geracao_kwh: float
    por_fonte_kwh: dict[str, float]
    excedente_kwh: float
    deficit_kwh: float
    pico_carga: Hora
    pico_saldo: Hora
    pior_deficit: Hora

    @property
    def autossuficiencia_pct(self) -> float:
        """Fração da carga atendida pela geração local na mesma hora."""
        atendido = sum(min(h.carga_kw, h.geracao_kw) for h in self.horas)
        return 100.0 * atendido / self.carga_kwh if self.carga_kwh else 0.0


def balanco(horas: list[Hora]) -> Balanco:
    por_fonte = {
        "solar": sum(h.solar_kw for h in horas),
        "eolica": sum(h.eolica_kw for h in horas),
        "hidro": sum(h.hidro_kw for h in horas),
    }
    return Balanco(
        horas=horas,
        carga_kwh=sum(h.carga_kw for h in horas),
        geracao_kwh=sum(h.geracao_kw for h in horas),
        por_fonte_kwh=por_fonte,
        excedente_kwh=sum(max(h.saldo_kw, 0.0) for h in horas),
        deficit_kwh=sum(max(-h.saldo_kw, 0.0) for h in horas),
        pico_carga=max(horas, key=lambda h: h.carga_kw),
        pico_saldo=max(horas, key=lambda h: h.saldo_kw),
        pior_deficit=min(horas, key=lambda h: h.saldo_kw),
    )


@dataclass
class ResultadoBateria:
    capacidade_kwh: float
    soc_inicial_kwh: float
    soc_final_kwh: float
    carregado_kwh: float       # energia que entrou do excedente
    descarregado_kwh: float    # energia entregue à carga
    deficit_restante_kwh: float
    excedente_descartado_kwh: float
    soc_por_hora: list[float]  # SOC ao fim de cada hora


def simular_bateria(
    horas: list[Hora],
    capacidade_kwh: float = 600.0,
    soc_inicial_pct: float = 50.0,
    eficiencia: float = EFICIENCIA_BATERIA,
) -> ResultadoBateria:
    """Simulação horária simples e rotulada (sem rede real).

    Excedente carrega a bateria (perde `1-eficiencia`); déficit descarrega
    (idem). O que não couber é descartado; o que faltar vem da rede.
    """
    if capacidade_kwh <= 0:
        raise ValueError("capacidade deve ser positiva")
    if not 0 <= soc_inicial_pct <= 100:
        raise ValueError("SOC inicial deve estar entre 0 e 100%")
    soc = capacidade_kwh * soc_inicial_pct / 100.0
    soc_inicial = soc
    carregado = descarregado = deficit_restante = descartado = 0.0
    soc_por_hora: list[float] = []
    for h in horas:
        if h.saldo_kw >= 0:
            entra = min(h.saldo_kw, (capacidade_kwh - soc) / eficiencia)
            soc += entra * eficiencia
            carregado += entra
            descartado += h.saldo_kw - entra
        else:
            falta = -h.saldo_kw
            entrega = min(falta, soc * eficiencia)
            soc -= entrega / eficiencia
            descarregado += entrega
            deficit_restante += falta - entrega
        soc_por_hora.append(round(soc, 6))
    return ResultadoBateria(
        capacidade_kwh=capacidade_kwh,
        soc_inicial_kwh=soc_inicial,
        soc_final_kwh=soc,
        carregado_kwh=carregado,
        descarregado_kwh=descarregado,
        deficit_restante_kwh=deficit_restante,
        excedente_descartado_kwh=descartado,
        soc_por_hora=soc_por_hora,
    )


@dataclass
class Emissoes:
    por_fonte_kg: dict[str, float]
    importacao_kg: float
    total_kg: float
    tudo_rede_kg: float

    @property
    def evitado_kg(self) -> float:
        return self.tudo_rede_kg - self.total_kg


def emissoes(b: Balanco, deficit_kwh: float | None = None) -> Emissoes:
    """Emissões com os fatores declarados em FATORES_GCO2_KWH."""
    deficit = b.deficit_kwh if deficit_kwh is None else deficit_kwh
    por_fonte = {
        fonte: kwh * FATORES_GCO2_KWH[fonte] / 1000.0
        for fonte, kwh in b.por_fonte_kwh.items()
    }
    importacao = deficit * FATORES_GCO2_KWH["rede"] / 1000.0
    return Emissoes(
        por_fonte_kg=por_fonte,
        importacao_kg=importacao,
        total_kg=sum(por_fonte.values()) + importacao,
        tudo_rede_kg=b.carga_kwh * FATORES_GCO2_KWH["rede"] / 1000.0,
    )


CURVAS_EXEMPLO_CSV = """hora,carga_kw,solar_kw,eolica_kw,hidro_kw
0,430,0,310,300
1,405,0,330,300
2,390,0,345,300
3,380,0,320,300
4,385,0,295,300
5,420,0,270,300
6,510,25,250,300
7,640,95,230,310
8,720,190,215,320
9,760,300,205,320
10,790,405,195,320
11,815,475,190,320
12,830,520,185,320
13,825,505,195,320
14,810,450,210,320
15,800,375,225,320
16,820,285,245,320
17,880,180,270,330
18,950,80,300,340
19,985,15,330,340
20,940,0,355,330
21,860,0,365,320
22,720,0,350,310
23,560,0,335,300
"""


def fmt(n: float, casas: int = 1) -> str:
    texto = f"{n:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def demo() -> dict:
    horas = analisar_csv(CURVAS_EXEMPLO_CSV)
    b = balanco(horas)
    bat = simular_bateria(horas, capacidade_kwh=600.0)
    emi = emissoes(b, deficit_kwh=bat.deficit_restante_kwh)
    return {"horas": horas, "balanco": b, "bateria": bat, "emissoes": emi}


def texto_demo() -> str:
    d = demo()
    b, bat, emi = d["balanco"], d["bateria"], d["emissoes"]
    linhas = [
        "ARA 922 — Energia (demo determinística, dia sintético de exemplo)",
        "Simulação rotulada: curvas inventadas, bateria de brinquedo, sem rede real.",
        "",
        f"Carga do dia: {fmt(b.carga_kwh, 0)} kWh · geração local: {fmt(b.geracao_kwh, 0)} kWh "
        f"(solar {fmt(b.por_fonte_kwh['solar'], 0)} · eólica {fmt(b.por_fonte_kwh['eolica'], 0)} · "
        f"hidro {fmt(b.por_fonte_kwh['hidro'], 0)})",
        f"Pico de carga: {fmt(b.pico_carga.carga_kw, 0)} kW às {b.pico_carga.hora}h · "
        f"maior excedente: {fmt(b.pico_saldo.saldo_kw, 0)} kW às {b.pico_saldo.hora}h · "
        f"pior déficit: {fmt(b.pior_deficit.saldo_kw, 0)} kW às {b.pior_deficit.hora}h",
        f"Sem bateria: excedente {fmt(b.excedente_kwh, 0)} kWh · déficit (rede) {fmt(b.deficit_kwh, 0)} kWh · "
        f"autossuficiência horária {fmt(b.autossuficiencia_pct)}%",
        "",
        f"Bateria simulada de {fmt(bat.capacidade_kwh, 0)} kWh (SOC inicial 50%, eficiência {fmt(EFICIENCIA_BATERIA * 100, 0)}%):",
        f"  carregou {fmt(bat.carregado_kwh)} kWh do excedente · entregou {fmt(bat.descarregado_kwh)} kWh à carga",
        f"  déficit restante {fmt(bat.deficit_restante_kwh)} kWh · excedente descartado {fmt(bat.excedente_descartado_kwh)} kWh · "
        f"SOC final {fmt(bat.soc_final_kwh)} kWh",
        "",
        "Emissões com fatores declarados (gCO2/kWh: solar 45 · eólica 11 · hidro 24 · rede 420):",
        f"  total {fmt(emi.total_kg)} kg CO2 · se tudo viesse da rede: {fmt(emi.tudo_rede_kg)} kg · "
        f"evitado {fmt(emi.evitado_kg)} kg",
    ]
    return "\n".join(linhas) + "\n"


def texto_balanco(b: Balanco) -> str:
    linhas = [
        "Balanço horário (kW) — saldo positivo = excedente, negativo = importa da rede",
        "hora  carga  solar  eólica  hidro  geração   saldo",
    ]
    for h in b.horas:
        linhas.append(
            f"{h.hora:>4}  {h.carga_kw:>5.0f}  {h.solar_kw:>5.0f}  {h.eolica_kw:>6.0f}  "
            f"{h.hidro_kw:>5.0f}  {h.geracao_kw:>7.0f}  {h.saldo_kw:>+6.0f}"
        )
    linhas.append(
        f"Totais: carga {fmt(b.carga_kwh, 0)} kWh · geração {fmt(b.geracao_kwh, 0)} kWh · "
        f"excedente {fmt(b.excedente_kwh, 0)} kWh · déficit {fmt(b.deficit_kwh, 0)} kWh · "
        f"autossuficiência {fmt(b.autossuficiencia_pct)}%"
    )
    return "\n".join(linhas) + "\n"


def texto_bateria(bat: ResultadoBateria) -> str:
    return (
        f"Bateria simulada (brinquedo rotulado): {fmt(bat.capacidade_kwh, 0)} kWh, "
        f"SOC inicial {fmt(bat.soc_inicial_kwh)} kWh, eficiência {fmt(EFICIENCIA_BATERIA * 100, 0)}%\n"
        f"  carregou {fmt(bat.carregado_kwh)} kWh · entregou {fmt(bat.descarregado_kwh)} kWh · "
        f"SOC final {fmt(bat.soc_final_kwh)} kWh\n"
        f"  déficit restante (rede) {fmt(bat.deficit_restante_kwh)} kWh · "
        f"excedente descartado {fmt(bat.excedente_descartado_kwh)} kWh\n"
    )


def texto_emissoes(emi: Emissoes) -> str:
    linhas = ["Emissões estimadas com fatores declarados (gCO2/kWh):"]
    for fonte in ("solar", "eolica", "hidro"):
        linhas.append(
            f"  {fonte:<7} {fmt(FATORES_GCO2_KWH[fonte], 0):>4} g/kWh → {fmt(emi.por_fonte_kg[fonte])} kg CO2"
        )
    linhas.append(f"  rede    {fmt(FATORES_GCO2_KWH['rede'], 0):>4} g/kWh → {fmt(emi.importacao_kg)} kg CO2 (importação)")
    linhas.append(
        f"  total {fmt(emi.total_kg)} kg · tudo da rede seria {fmt(emi.tudo_rede_kg)} kg · "
        f"evitado {fmt(emi.evitado_kg)} kg"
    )
    return "\n".join(linhas) + "\n"


def grafico_svg() -> str:
    """SVG determinístico: carga x geração ao longo do dia de exemplo."""
    horas = analisar_csv(CURVAS_EXEMPLO_CSV)
    W, H = 820, 460
    x0, x1, y0, y1 = 70, 780, 70, 390
    max_kw = 1100.0

    def px(h: int) -> float:
        return x0 + (x1 - x0) * h / 23

    def py(kw: float) -> float:
        return y1 - (y1 - y0) * kw / max_kw

    def linha(valores: list[float], cor: str, largura: int = 3) -> str:
        pontos = " ".join(f"{px(h):.1f},{py(v):.1f}" for h, v in enumerate(valores))
        return f'<polyline points="{pontos}" fill="none" stroke="{cor}" stroke-width="{largura}"/>'

    grade = "\n  ".join(
        f'<line x1="{x0}" y1="{py(v):.1f}" x2="{x1}" y2="{py(v):.1f}" stroke="#d8cfb4"/>'
        f'<text x="{x0 - 8}" y="{py(v) + 4:.1f}" text-anchor="end" font-size="12" fill="#6b6250">{v}</text>'
        for v in (0, 250, 500, 750, 1000)
    )
    rotulos = "\n  ".join(
        f'<text x="{px(h):.1f}" y="{y1 + 20}" text-anchor="middle" font-size="12" fill="#6b6250">{h}h</text>'
        for h in (0, 6, 12, 18, 23)
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <rect width="{W}" height="{H}" fill="#f6f0dd"/>
  <text x="40" y="40" font-family="Georgia, serif" font-size="24" fill="#173f3a">Carga × geração — dia de exemplo (kW)</text>
  <text x="40" y="60" font-family="Georgia, serif" font-size="14" fill="#6b6250">ARA 922 Energia · curvas sintéticas rotuladas, sem medição real</text>
  {grade}
  {linha([h.geracao_kw for h in horas], "#c98a2d", 3)}
  {linha([h.carga_kw for h in horas], "#173f3a", 3)}
  {rotulos}
  <rect x="560" y="84" width="14" height="4" fill="#173f3a"/>
  <text x="582" y="90" font-size="14" fill="#173f3a">carga</text>
  <rect x="650" y="84" width="14" height="4" fill="#c98a2d"/>
  <text x="672" y="90" font-size="14" fill="#173f3a">geração local</text>
  <text x="40" y="{H - 16}" font-family="Georgia, serif" font-size="13" fill="#6b6250">Fonte: exemplo/curvas.csv (sintético) · pico de carga 985 kW às 19h</text>
</svg>
"""
