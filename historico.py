from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

def registrar_conversao(
        caminho: Path,
        categoria: str,
        valor: float,
        origem: str,
        destino: str,
        resultado: float,
) -> dict:
    registro = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "categoria": categoria,
        "valor": valor,
        "origem": origem.strip().upper(),
        "destino": destino.strip().upper(),
        "resultado": resultado,
    }

    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open('a', encoding='utf-8') as arquivo:
        arquivo.write(json.dumps(registro, ensure_ascii=False) + '\n')

    return registro

def ler_historico(caminho: Path, limite: int | None = None) -> list[dict]:
    if not caminho.exists():
        return []

    registros: list[dict] = []
    for linha in caminho.read_text(encoding='utf-8').splitlines():
        linha = linha.strip()
        if not linha:
            continue
        registros.append(json.loads(linha))

    if limite is not None and limite >= 0:
        return registros[-limite:]
    return registros