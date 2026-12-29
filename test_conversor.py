import json
import pytest

from conversor import carregar_taxas, converter_moeda, converter_temperatura
from historico import ler_historico, registrar_conversao


def test_temperatura_kelvin_negativo_falha():
    with pytest.raises(ValueError):
        converter_temperatura(-1, "K", "C")


def test_temperatura_abaixo_zero_absoluto_falha():
    with pytest.raises(ValueError):
        converter_temperatura(-300, "C", "K")


def test_moeda_negativa_falha():
    with pytest.raises(ValueError):
        converter_moeda(-10, "USD", "BRL", {"USD": 5.0})


def test_carregar_taxas_invalida(tmp_path):
    arquivo = tmp_path / "taxas.json"
    arquivo.write_text(json.dumps({"moedas_brl": {"USD": 0}}), encoding="utf-8")
    with pytest.raises(ValueError):
        carregar_taxas(arquivo)


def test_historico_gravar_e_ler_limite(tmp_path):
    arquivo = tmp_path / "historico.jsonl"
    registrar_conversao(arquivo, "moeda", 10, "usd", "brl", 50.0)
    registrar_conversao(arquivo, "temperatura", 0, "c", "f", 32.0)

    ultimos = ler_historico(arquivo, limite=1)
    assert len(ultimos) == 1
    assert ultimos[0]["categoria"] == "temperatura"
    assert ultimos[0]["origem"] == "C"