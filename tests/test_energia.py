import json
import os
import subprocess
import sys
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))

from energia.core import (  # noqa: E402
    CURVAS_EXEMPLO_CSV,
    Hora,
    analisar_csv,
    balanco,
    demo,
    emissoes,
    grafico_svg,
    simular_bateria,
)
from energia.server import Manipulador  # noqa: E402


class TestNucleo(unittest.TestCase):
    def test_balanco_do_exemplo(self):
        b = balanco(analisar_csv(CURVAS_EXEMPLO_CSV))
        self.assertEqual(b.carga_kwh, 16625)
        self.assertEqual(b.geracao_kwh, 17980)
        self.assertEqual(b.excedente_kwh, 2480)
        self.assertEqual(b.deficit_kwh, 1125)
        self.assertEqual((b.pico_carga.hora, b.pico_carga.carga_kw), (19, 985))
        self.assertAlmostEqual(b.autossuficiencia_pct, 93.233, places=2)

    def test_exemplo_csv_igual_ao_embutido(self):
        with open(os.path.join(RAIZ, "exemplo", "curvas.csv"), encoding="utf-8") as f:
            self.assertEqual(f.read(), CURVAS_EXEMPLO_CSV)

    def test_bateria_carrega_e_descarrega_com_eficiencia(self):
        horas = [Hora(0, 0, 100, 0, 0), Hora(1, 100, 0, 0, 0)]
        bat = simular_bateria(horas, capacidade_kwh=1000, soc_inicial_pct=0)
        self.assertEqual(bat.carregado_kwh, 100)
        self.assertAlmostEqual(bat.descarregado_kwh, 100 * 0.92 * 0.92)
        self.assertAlmostEqual(bat.deficit_restante_kwh, 100 - 100 * 0.92 * 0.92)
        self.assertAlmostEqual(bat.soc_final_kwh, 0)

    def test_bateria_da_demo(self):
        bat = demo()["bateria"]
        self.assertAlmostEqual(bat.descarregado_kwh, 557.0, places=6)
        self.assertAlmostEqual(bat.deficit_restante_kwh, 568.0, places=6)
        self.assertAlmostEqual(bat.soc_final_kwh, 69.0, places=6)

    def test_bateria_maior_reduz_deficit(self):
        horas = analisar_csv(CURVAS_EXEMPLO_CSV)
        pequena = simular_bateria(horas, capacidade_kwh=600)
        grande = simular_bateria(horas, capacidade_kwh=1200)
        self.assertLess(grande.deficit_restante_kwh, pequena.deficit_restante_kwh)
        self.assertAlmostEqual(grande.deficit_restante_kwh, 16.0, places=4)

    def test_emissoes_com_fatores_declarados(self):
        d = demo()
        emi = d["emissoes"]
        self.assertAlmostEqual(emi.por_fonte_kg["solar"], 3900 * 45 / 1000)
        self.assertAlmostEqual(emi.total_kg, 667.2, places=1)
        self.assertAlmostEqual(emi.tudo_rede_kg, 6982.5)
        self.assertGreater(emi.evitado_kg, 6000)

    def test_csv_invalido(self):
        with self.assertRaises(ValueError):
            analisar_csv("a,b\n1,2\n")
        with self.assertRaises(ValueError):
            analisar_csv(
                "hora,carga_kw,solar_kw,eolica_kw,hidro_kw\n25,1,1,1,1\n"
            )

    def test_grafico_deterministico(self):
        self.assertEqual(grafico_svg(), grafico_svg())
        self.assertIn("985 kW", grafico_svg())


class TestCliEServidor(unittest.TestCase):
    def test_cli_demo_e_versao(self):
        binario = os.path.join(RAIZ, "bin", "ara922")
        versao = subprocess.run([binario, "--version"], capture_output=True, text=True)
        self.assertIn("ara922 1.0.0", versao.stdout)
        demo_txt = subprocess.run([binario, "demo"], capture_output=True, text=True)
        self.assertIn("16.625 kWh", demo_txt.stdout)
        self.assertIn("667,2 kg CO2", demo_txt.stdout)

    def test_servidor_health_demo_e_simular(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manipulador)
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as r:
                health = json.load(r)
            self.assertEqual(health, {"ok": True, "agente": "ara922", "nome": "Energia", "porta": 9220})
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as r:
                self.assertIn("simulação rotulada", r.read().decode("utf-8"))
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as r:
                dados = json.load(r)
            self.assertEqual(dados["carga_kwh"], 16625)
            req = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/simular",
                data=json.dumps({"capacidade_kwh": 1200, "soc_inicial_pct": 50}).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req) as r:
                sim = json.load(r)
            self.assertAlmostEqual(sim["deficit_restante_kwh"], 16.0, places=4)
        finally:
            servidor.shutdown()


if __name__ == "__main__":
    unittest.main()
