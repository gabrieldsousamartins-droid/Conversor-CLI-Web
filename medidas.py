FATORES_DISTANCIA_M = {
    "MM": 0.001,
    "CM": 0.01,
    "M": 1.0,
    "KM": 1000.0,
    "MI": 1609.344,
    "FT": 0.3048,
    "IN": 0.0254,
}

FATORES_MASSA_KG = {
    "MG": 1e-6,
    "G": 0.001,
    "KG": 1.0,
    "LB": 0.45359237,
    "OZ": 0.028349523125,
}

def _converter_por_base(
        valor: float,
        origem: str,
        destino: str,
        fatores: dict[str, float],
        rotulo: str,

) -> float:
    
    origem = origem.strip().upper()
    destino = destino.strip().upper()
    
    if valor < 0:
        raise ValueError(f"{rotulo.capitalize()} não pode ser negativa: {valor}")
    if origem not in fatores:
        raise ValueError(f"unidade de {rotulo} invalida: {origem}")
    if destino not in fatores:
        raise ValueError(f"unidade de {rotulo} invalidada: {destino}")

    if origem == destino:
        return valor

    valor_base = valor * fatores[origem]
    return valor_base / fatores[destino]

def converter_distancia(valor: float, origem: str, destino: str) -> float:
    return _converter_por_base(valor, origem, destino, FATORES_DISTANCIA_M, "distancia")

def converter_massa(valor: float, origem: str, destino: str) -> float:
    return _converter_por_base(valor,origem,destino,FATORES_MASSA_KG, "massa")