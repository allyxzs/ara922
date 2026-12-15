"""Servidor local do ARA 922 — só 127.0.0.1:9220, stdlib."""
from __future__ import annotations

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import analisar_csv, balanco, demo, emissoes, simular_bateria, CURVAS_EXEMPLO_CSV
from .web import pagina_html

PORTA = 9220


def _demo_json() -> dict:
    d = demo()
    b, bat, emi = d["balanco"], d["bateria"], d["emissoes"]
    return {
        "nota": "dia sintético de exemplo; bateria simulada rotulada",
        "carga_kwh": b.carga_kwh,
        "geracao_kwh": b.geracao_kwh,
        "por_fonte_kwh": b.por_fonte_kwh,
        "excedente_kwh": b.excedente_kwh,
        "deficit_kwh": b.deficit_kwh,
        "autossuficiencia_pct": b.autossuficiencia_pct,
        "pico_carga": {"hora": b.pico_carga.hora, "kw": b.pico_carga.carga_kw},
        "bateria": asdict(bat),
        "emissoes": {**asdict(emi), "evitado_kg": emi.evitado_kg},
        "horas": [asdict(h) | {"geracao_kw": h.geracao_kw, "saldo_kw": h.saldo_kw} for h in b.horas],
    }


class Manipulador(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silêncio no terminal
        pass

    def _json(self, status: int, corpo: dict) -> None:
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self) -> None:
        if self.path == "/":
            dados = pagina_html().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)
        elif self.path == "/api/health":
            self._json(200, {"ok": True, "agente": "ara922", "nome": "Energia", "porta": PORTA})
        elif self.path == "/api/demo":
            self._json(200, _demo_json())
        else:
            self._json(404, {"erro": "rota não encontrada"})

    def do_POST(self) -> None:
        if self.path != "/api/simular":
            self._json(404, {"erro": "rota não encontrada"})
            return
        try:
            tamanho = min(int(self.headers.get("Content-Length", 0)), 16384)
            corpo = json.loads(self.rfile.read(tamanho) or b"{}")
            horas = analisar_csv(CURVAS_EXEMPLO_CSV)
            bat = simular_bateria(
                horas,
                capacidade_kwh=float(corpo.get("capacidade_kwh", 600)),
                soc_inicial_pct=float(corpo.get("soc_inicial_pct", 50)),
            )
            b = balanco(horas)
            emi = emissoes(b, deficit_kwh=bat.deficit_restante_kwh)
            self._json(200, {**asdict(bat), "emissoes_total_kg": emi.total_kg})
        except (ValueError, TypeError) as e:
            self._json(400, {"erro": str(e)})


def servir(porta: int = PORTA) -> None:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)
    print(f"ARA 922 Energia em http://127.0.0.1:{porta}/ (só localhost)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
