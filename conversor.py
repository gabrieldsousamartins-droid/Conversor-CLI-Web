import json
import math
from datetime import datetime, timezone
from pathlib import Path
from historico import registrar_conversao
from medidas import converter_distancia, converter_massa

def converter_temperatura(valor: float, origem: str, destino: str) -> float:
    if not math.isfinite(valor):
        raise ValueError('valor de temperatura deve ser finito')
    
    origem = origem.upper()
    destino = destino.upper()

    if origem == "C" and valor < -273.15:
        raise ValueError("temperatura em celsius abaixo do zero absoluto (-273,15°C).")
    if origem == "F" and valor < -459.67:
        raise ValueError("temperatura em fahrenheit abaixo do zero absoluto")
    if origem == "K" and valor < 0:
        raise ValueError('temperatura em Kelvin nao pode ser negativa')
    
    if origem == destino:
        return valor
    
    if origem == "C":
        celsius = valor
    elif origem == "F":
        celsius = (valor - 32) * 5 / 9
    elif origem == "K":
        celsius = valor - 273.15
    else:
        raise ValueError(f"unidade de temperatura invalida: {origem}")
   
    if destino == "C":
        return celsius
    elif destino == "F":
        return celsius * 9 / 5 + 32
    elif destino == "K":
        return celsius + 273.15
    else:
        raise ValueError(f"unidade de temperatura invalida {destino}")

def carregar_taxas(caminho: Path) -> dict[str, float]:
    try:
        raw = caminho.read_text(encoding='utf-8')
        dados = json.loads(raw)
    except FileNotFoundError as exc:
        raise ValueError(f'Arquivo de taxas nao encontrado: {caminho}') from exc
    except json.JSONDecodeError as exc:
        raise ValueError('Chave "moedas_brl" ausente ou invalida no JSON.')

    moedas = dados.get("moedas_brl")
    if not isinstance(moedas, dict):
        raise ValueError('Chave"moedas_brl"ausente ou invalida no JSON' )

    taxas: dict[str, float] = {}
    for codigo, cotacao in moedas.items():
        if isinstance(cotacao, bool) or not isinstance(cotacao, (int,float)):
            raise ValueError(f'taxa deve ser positiva para {codigo}.')
        cotacao_f = float(cotacao)
        if not math.isfinite(cotacao_f) or cotacao_f <= 0:    
            raise ValueError (f"taxa deve ser positiva para {codigo}.")
        taxas[codigo.strip().upper()] = cotacao_f
    
    return taxas

def converter_moeda(
    valor: float,
    origem: str,
    destino: str,
    taxas_brl: dict[str, float]
) -> float:
    if not math.isfinite(valor) or valor < 0:
        raise ValueError('valo monetario deve ser finito e não negativo.')

    origem = origem.upper()
    destino = destino.upper()

    if origem == destino:
        return valor

    if origem == "BRL":
        valor_brl = valor
    elif origem in taxas_brl:
        valor_brl = valor * taxas_brl[origem]
    else:
        raise ValueError(f"moeda não suportada: {origem}")

    if destino == "BRL":
        return valor_brl
    if destino in taxas_brl:
        return valor_brl / taxas_brl[destino]

    raise ValueError(f"moeda não suportada: {destino}")

def main() -> None:
    caminho_taxas = Path(__file__). with_name("taxas.json")
    taxas = carregar_taxas(caminho_taxas)

    print("1 - temperatura (C, F, K)")
    print("2 - Moeda (BRL, USD, EUR, GBP)")
    print("3 - Distância (mm, cm, m, km, mi, ft, in)")
    print("4 - Massa(mg, g, kg, lb, oz)")
    opcao = input("Escolha: ").strip()

    try:
        if opcao == "5":
            from historico import ler_historico

            itens = ler_historico(caminho_historico, limite=10)
            if not itens:
                print("historico vazio")
                return
            for item in itens:
                print(
                    f"[{item['timestamp']}] {item['categoria']}: "
                    f"{item['valor']} {item['origem']} -> {item['resultado']:.4f} {item['destino']}"
                )
            return
        
        valor = float(input("Valor: ").replace(",", "."))
        origem = input("De: ").strip()
        destino = input("Para: ").strip()

        if opcao == "1":
            categoria = "temperatura"
            resultado = converter_temperatura(valor,origem,destino)
        elif opcao == "2":
            categoria = "moeda"
            taxas = carregar_taxas(caminho_taxas)
            resultado = converter_moeda(valor, origem, destino, taxas)
        elif opcao == "3":
            categoria = "distancia"
            resultado = converter_distancia(valor, origem, destino)
        elif opcao == "4":
            categoria = "massa"
            resultado = converter_massa(valor, origem, destino)
        else:
            print("Opção inválida.")
            return

        registrar_conversao(
            caminho_historico,
            categoria=categoria,
            valor=valor,
            origem=origem,
            destino=destino,
            resultado=resultado,
        )
        print(f"Resultado: { resultado: .2f}")
    except ValueError as erro:
        print(f"Erro: {erro}")

if __name__ == "__main__":
    main()