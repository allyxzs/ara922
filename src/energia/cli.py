"""CLI do ARA 922 — Energia (local, só stdlib)."""
from __future__ import annotations

import argparse
import os
import sys

from . import __version__
from .core import (
    analisar_csv,
    balanco,
    emissoes,
    grafico_svg,
    simular_bateria,
    texto_balanco,
    texto_bateria,
    texto_demo,
    texto_emissoes,
)
from .server import servir

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
EXEMPLO = os.path.normpath(os.path.join(RAIZ, "exemplo", "curvas.csv"))


def _horas(arquivo: str | None):
    caminho = arquivo or EXEMPLO
    with open(caminho, encoding="utf-8") as f:
        return analisar_csv(f.read())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ara922",
        description="ARA 922 Energia — balanço, bateria simulada e emissões, "
        "local e privado. Dados de exemplo sintéticos e rotulados.",
    )
    parser.add_argument("--version", action="version", version=f"ara922 {__version__}")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("demo", help="demonstração determinística (offline)")
    for nome, ajuda in [
        ("balanco", "balanço horário de um CSV de curvas"),
        ("emissoes", "emissões com fatores declarados"),
    ]:
        p = sub.add_parser(nome, help=ajuda)
        p.add_argument("arquivo", nargs="?", help="CSV (padrão: exemplo/curvas.csv)")
    p = sub.add_parser("bateria", help="simula a bateria sobre as curvas")
    p.add_argument("arquivo", nargs="?", help="CSV (padrão: exemplo/curvas.csv)")
    p.add_argument("--capacidade", type=float, default=600.0, help="kWh (padrão: 600)")
    p.add_argument("--soc-inicial", type=float, default=50.0, help="%% (padrão: 50)")
    p = sub.add_parser("grafico", help="gráfico SVG carga × geração")
    p.add_argument("arquivo", nargs="?", help="destino (padrão: stdout)")
    sub.add_parser("serve", help="interface web em http://127.0.0.1:9220/")
    args = parser.parse_args(argv)

    try:
        if args.comando in (None, "demo"):
            if args.comando is None:
                parser.print_help()
                return 0
            sys.stdout.write(texto_demo())
        elif args.comando == "balanco":
            sys.stdout.write(texto_balanco(balanco(_horas(args.arquivo))))
        elif args.comando == "bateria":
            bat = simular_bateria(
                _horas(args.arquivo),
                capacidade_kwh=args.capacidade,
                soc_inicial_pct=args.soc_inicial,
            )
            sys.stdout.write(texto_bateria(bat))
        elif args.comando == "emissoes":
            horas = _horas(args.arquivo)
            bat = simular_bateria(horas)
            sys.stdout.write(texto_emissoes(emissoes(balanco(horas), bat.deficit_restante_kwh)))
        elif args.comando == "grafico":
            svg = grafico_svg()
            if args.arquivo:
                with open(args.arquivo, "w", encoding="utf-8") as f:
                    f.write(svg)
                print(f"gráfico escrito em {args.arquivo}")
            else:
                sys.stdout.write(svg)
        elif args.comando == "serve":
            servir()
    except (OSError, ValueError) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
