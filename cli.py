from __future__ import annotations
import argparse
from pathlib import Path

from conversor import converter_moeda, converter_temperatura
from cotacoes_api import obter_taxas_brl
from historico import ler_historico, registrar_conversao
from medidas import converter_distancia, converter_massa

BASE_DIR = Path(__file__).resolve().parent
CAMINHO_FALLBACK = BASE_DIR / "taxas.json"
CAMINHO_CACHE = BASE_DIR / "cache_taxas.json"
CAMINHO_HISTORICO = BASE_DIR / "historico.jsonl"


def main() -> None:
    parser = argparse.ArgumentParser(description="Conversor modular via CLI")
    subparsers = parser.add_subparsers(dest="comando", required=True)

    conv = subparsers.add_parser("converter", help="Converte um valor")
    conv.add_argument("categoria", choices=["moeda", "temperatura", "distancia", "massa"])
    conv.add_argument("valor", type=float)
    conv.add_argument("origem")
    conv.add_argument("destino")
    conv.add_argument("--forcar-atualizacao", action="store_true", help="Ignora TTL do cache de câmbio")

    hist = subparsers.add_parser("historico", help="Exibe conversões recentes")
    hist.add_argument("--limite", type=int, default=10)

    args = parser.parse_args()

    if args.comando == "historico":
        for item in ler_historico(CAMINHO_HISTORICO, limite=args.limite):
            print(
                f"{item['timestamp']} | {item['categoria']} | "
                f"{item['valor']} {item['origem']} -> {item['resultado']:.4f} {item['destino']}"
            )
        return

    categoria = args.categoria.lower()
    origem = args.origem.strip()
    destino = args.destino.strip()
    fonte_info = ""

    if categoria == "temperatura":
        resultado = converter_temperatura(args.valor, origem.upper(), destino.upper())
    elif categoria == "distancia":
        resultado = converter_distancia(args.valor, origem.lower(), destino.lower())
    elif categoria == "massa":
        resultado = converter_massa(args.valor, origem.lower(), destino.lower())
    else:
        cotacao = obter_taxas_brl(
            CAMINHO_FALLBACK,
            CAMINHO_CACHE,
            forcar_atualizacao=args.forcar_atualizacao,
        )
        resultado = converter_moeda(args.valor, origem.upper(), destino.upper(), cotacao.taxas_brl)
        fonte_info = f" [fonte: {cotacao.fonte}, atualizado_em: {cotacao.atualizado_em}]"

    registrar_conversao(
        CAMINHO_HISTORICO,
        categoria=categoria,
        valor=args.valor,
        origem=origem,
        destino=destino,
        resultado=resultado,
    )
    print(f"{args.valor} {origem} = {resultado:.4f} {destino}{fonte_info}")

if __name__ == "__main__":
    main()