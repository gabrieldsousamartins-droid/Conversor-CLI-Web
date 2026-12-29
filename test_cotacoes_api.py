import json
from cotacoes_api import obter_taxas_brl


def test_usa_api_e_cria_cache(tmp_path):
    fallback = tmp_path / "taxas.json"
    cache = tmp_path / "cache_taxas.json"
    fallback.write_text(json.dumps({"moedas_brl": {"USD": 5.0}}), encoding="utf-8")

    def fake_fetcher(url, timeout=5.0):
        return {"rates": {"USD": 0.2}}  # 1 / 0.2 = 5.0 BRL

    res = obter_taxas_brl(fallback, cache, fetcher=fake_fetcher)
    assert res.fonte == "api"
    assert round(res.taxas_brl["USD"], 2) == 5.0
    assert cache.exists()

    # Segunda chamada dentro do TTL não deve chamar a rede
    def fail_fetcher(url, timeout=5.0):
        raise AssertionError("Não deveria chamar a API")

    res2 = obter_taxas_brl(fallback, cache, fetcher=fail_fetcher)
    assert res2.fonte == "cache"


def test_fallback_quando_api_falha_sem_cache(tmp_path):
    fallback = tmp_path / "taxas.json"
    cache = tmp_path / "cache_taxas.json"
    fallback.write_text(json.dumps({"moedas_brl": {"EUR": 6.0}}), encoding="utf-8")

    def broken_fetcher(url, timeout=5.0):
        raise TimeoutError("sem rede")

    res = obter_taxas_brl(fallback, cache, fetcher=broken_fetcher)
    assert res.fonte == "fallback"
    assert res.taxas_brl["EUR"] == 6.0