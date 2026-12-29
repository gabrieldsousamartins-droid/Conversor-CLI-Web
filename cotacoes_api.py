from __future__ import annotations

import json
import math
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_API_URL = "https://open.er-api.com/v6/latest/BRL"

@dataclass(frozen=True)
class ResultadoCotacao:
    taxas_brl: dict[str, float]
    fonte: str
    atualizado_em: str

def _parse_iso(valor: str |None) -> datetime | None:
    if not valor:
        return None
    try:
        dt = datetime.fromisoformat(valor)
        if dt.tzinfo is None:
            return dt.replace(tzinfo= timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None

def _normalizar_taxas_brl(taxas: dict[str, object]) -> dict[str, float]:
    normalizadas: dict[str, float] = {}
    for codigo, valor in taxas.items():
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            continue
        num = float(valor)
        if math.isfinite(num) and num > 0:
            normalizadas[codigo.upper()] = num
    if not normalizadas:
        raise ValueError("Nenhuma taxa valida encontrada.")
    return normalizadas

def _extrair_taxas_brl_de_payload(payload: dict) -> dict[str, float]:
    if isinstance(payload.get("moedas_brl"), dict):
        return _normalizar_taxas_brl(payload["moedas_brl"])
    rates = payload.get("rates")
    if isinstance(rates, dict):
        invertidas: dict[str, float] = {}
        for codigo, taxa_por_brl in rates.items():
            if isinstance(taxa_por_brl, bool) or not isinstance(taxa_por_brl,(int,float)):
                continue
            taxa_f = float(taxa_por_brl)
            if math.isfinite(taxa_f) and taxa_f > 0:
                invertidas[codigo.strip().upper()] = 1.0 / taxa_f
        if invertidas:
            return invertidas
    raise ValueError("Formato de resposta de cambia não reconhecido")

def _ler_cache(caminho_cache: Path) -> tuple[dict[str, float], datetime] | None:
    if not caminho_cache.exists():
        return None
    try: 
        dados = json.loads(caminho_cache.read_text(encoding="utf-8"))
        atualizado_em = _parse_iso(dados.get("atualizado_em"))
        taxas = dados.get("moedas_brl")
        if atualizado_em is None or not isinstance(taxas, dict):
            return None
        return _normalizar_taxas_brl(taxas), atualizado_em
    except (OSError, json.JSONDecodeError, ValueError):
        return None

def _salvar_cache(caminho_cache: Path, taxas_brl: dict[str, float], agora: datetime) -> None:
    caminho_cache.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "atualizado_em": agora.isoformat(),
        "moedas_brl": taxas_brl,
    }
    caminho_cache.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8"
    )

def _carregar_fallback(caminho_fallback: Path) -> dict[str, float]:
    dados = json.loads(caminho_fallback.read_text(encoding="utf-8"))
    if isinstance(dados, dict) and isinstance(dados.get("moedas_brl"), dict):
        return _normalizar_taxas_brl(dados["moedas_brl"])
    raise ValueError("Fallback taxas.json inválido ou sem 'moedas_brl'.")

def buscar_http_json(url: str, timeout: float = 5.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "conversor-python/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        corpo = resp.read().decode("utf-8")
    dados = json.loads(corpo)
    if not isinstance(dados, dict):
        raise ValueError("resposta JSON da API não e um objeto.")
    return dados

def obter_taxas_brl(
    caminho_fallback: Path,
    caminho_cache: Path,
    *,
    api_url: str = DEFAULT_API_URL,
    ttl_minutos: int = 60,
    timeout: float = 5.0,
    forcar_atualizacao: bool = False,
    fetcher: Callable[[str, float], dict] = buscar_http_json,
) -> ResultadoCotacao:
    agora = datetime.now(timezone.utc)
    cache = _ler_cache(caminho_cache)

    if cache is not None and not forcar_atualizacao:
        taxas_cache, atualizado_em = cache
        if agora - atualizado_em < timedelta(minutes=ttl_minutos):
            return ResultadoCotacao(
                taxas_brl=taxas_cache,
                fonte="cache",
                atualizado_em=atualizado_em.isoformat(),
            )
    try:
        payload = fetcher(api_url, timeout=timeout)
        taxas_api = _extrair_taxas_brl_de_payload(payload)
        _salvar_cache(caminho_cache, taxas_api, agora)
        return ResultadoCotacao(
            taxas_brl=taxas_api,
            fonte="api",
            atualizado_em=agora.isoformat()
        )
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError):
        if cache is not None:
            taxas_cache, atualizado_em= cache
            return ResultadoCotacao(
                taxas_brl=taxas_cache,
                fonte="cache",
                atualizado_em=atualizado_em.isoformat(),
            )

        taxas_fallback = _carregar_fallback(caminho_fallback)
        return ResultadoCotacao(
            taxas_brl=taxas_fallback,
            fonte="fallback",
            atualizado_em="offline"
        )