from __future__ import annotations
from pathlib import Path
from flask import Flask, jsonify, render_template_string, request
from conversor import converter_moeda, converter_temperatura
from cotacoes_api import obter_taxas_brl
from historico import ler_historico, registrar_conversao
from medidas import converter_distancia, converter_massa
import os

BASE_DIR = Path(__file__).resolve().parent
CAMINHO_FALLBACK = BASE_DIR / "taxas.json"
CAMINHO_CACHE = BASE_DIR / "cache_taxas.json"
CAMINHO_HISTORICO = BASE_DIR / "historico.jsonl"

app = Flask(__name__)

HTML_TEMPLATE = """<!doctype html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Conversor</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 780px; 2rem auto; padding: 0 irem; }
        form { display: grid; grid-template-columns: repeat(4, 1fr) auto; gap: .5rem; align-itens: end}
        input, select, button { padding: .55rem . 7rem; font-size: .95rem; }
        .meta { margin-top: .5rem; font-size: .85rem; color: #555; }
        .card { margin-top: 1.25rem; padding: 1rem; border: 1px solid #ddd; border-radius: 8px; }
        .erro { border-color: #c62828; color: #8e0000; background: #fdecea; }
        table { width: 100%; border-collapse: collapse; margin-top: .75rem; font-size: .9rem; }
        th, td { text-align: left; padding: .45rem; border-bottom: 1px solid #eee; }
    </style>
</head>
<body>
    <h1>Conversor</h1>
    <form method="post">
        <label>Categoria
            <select name="categoria">
                <option value="moeda">moeda</option>
                <option value="temperatura">temperatura</option>
                <option value="distancia">distancia</option>
                <option value="massa">massa</option>
            </select>
        </label>
        <label>Valor <input type="number" step="any" name="valor" required></label>
        <label>Origem <input type="text" name="origem" placeholder="USD / C / KM" required></label>
        <label>Destino <input type="text" name="destino" placeholder="BRL / F / m" required></label>
        <button type="submit">Converter</button>
        <label class="meta"><input type="checkbox" name="forcar_atualizacao" value="1"> Forçar API</label>
    </form>
    {%if erro %}
        <div class="card erro">{{ erro }}</div>
    {% endif %}
    {% if resultado %}
        <div class="card">
            <strong>Histórico recente</strong>
            <table>
                <thead><tr><th>Hora</th><th>Conversão</th></tr></thead>
                <tbody>
                {% for item in historico %}
                    <tr>
                        <td>{{ item.timestamp }}</td>
                        <td>{{ item.categoria }}</td>
                        <td>{{ item.valor }} {{ item.origem }} -> {{ "%.4f"|format(item.resultado) }} {{ item.destino }}</td>
                    </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% endif %}
</body>
</html>
"""

def _executar_conversao(
        categoria: str,
        valor: float,
        origem: str,
        destino: str,
        *,
        forcar_atualizacao: bool = False,
) -> dict:
    categoria_norm= categoria .strip().lower()
    origem_norm = origem.strip()
    destino_norm = destino.strip()
    meta_cotacao: dict[str, str] | None = None

    if categoria_norm == "temperatura":
        resultado = converter_temperatura(valor, origem_norm.upper(), destino_norm.upper())
    elif categoria_norm == "distancia":
        resultado = converter_distancia(valor, origem_norm.lower(), destino_norm.lower())
    elif categoria_norm =="massa":
        resultado = converter_massa(valor, origem_norm.lower(), destino_norm.lower())
    elif categoria_norm == "moeda":
        try:
            cotacao = obter_taxas_brl(
                CAMINHO_FALLBACK,
                CAMINHO_CACHE,
                forcar_atualizacao=forcar_atualizacao,
            )
            resultado = converter_moeda(
                valor,
                origem_norm.upper(),
                destino_norm.upper(),
                cotacao.taxas_brl,
            )
        except (OSError, KeyError, ValueError) as exc:
            raise RuntimeError(
                "Não foi possível obter cotações no momento (API, cache ou taxas.json indisponíveis)."
            ) from exc
        meta_cotacao = {"fonte": cotacao.fonte, "atualizado_em": cotacao.atualizado_em}
    
    registrar_conversao(
        CAMINHO_HISTORICO,
        categoria=categoria_norm,
        valor=valor,
        origem=origem_norm,
        destino=destino_norm,
        resultado=resultado,
    )

    payload = {
        "categoria": categoria_norm,
        "valor": valor,
        "origem": origem_norm,
        "destino": destino_norm,
        "resultado": resultado,
    }
    if meta_cotacao is not None:
        payload["cotacao"] = meta_cotacao
    return payload

@app.get("/")
def index():
    historico = ler_historico(CAMINHO_HISTORICO, limite=15)
    return render_template_string(HTML_TEMPLATE, historico=historico, resultado=None, erro=None)

@app.post("/")
def index_post():
    historico = ler_historico(CAMINHO_HISTORICO, limite=15)
    try:
        valor = float(request.form.get("valor", ""))
        dados = _executar_conversao(
            categoria=request.form.get("categoria", ""),
            valor=valor,
            origem=request.form.get("origem", ""),
            destino=request.form.get("destino", ""),
            forcar_atualizacao=bool(request.form.get("forcar_atualizacao")),
        )
        historico = ler_historico(CAMINHO_HISTORICO, limite=15)
        return render_template_string(HTML_TEMPLATE, historico=historico, resultado=dados, erro=None)
    except RuntimeError as exc:
        return (
            render_template_string(
                HTML_TEMPLATE,
                historico=historico,
                resultado=None,
                erro=str(exc),
            ),
            503,
        )
    except (ValueError, KeyError) as exc:
        return (
            render_template_string(
                HTML_TEMPLATE,
                historico=historico,
                resultado=None,
                erro=str(exc),
            ),
            400,
        )
    
@app.post("/api/converter")
def api_converter():
    corpo = request.get_json(silent=True) or {}
    try:
        valor = float(corpo["valor"])
        dados = _executar_conversao(
            categoria=str(corpo.get("categoria", "")),
            valor=valor,
            origem=str(corpo.get("origem", "")),
            destino=str(corpo.get("destino", "")),
            forcar_atualizacao=bool(corpo.get("forcar_atualizacao")),
        )
        return jsonify(dados), 200
    except RuntimeError as exc:
        return jsonify({"erro": str(exc)}), 503
    except (KeyError, TypeError, ValueError) as exc:
        return jsonify({"erro": str(exc)}), 400

@app.get("/api/historico")
def api_historico():
    limite_raw = request.args.get("limite", "20")
    try:
        limite = max(1, min(int(limite_raw), 200))
    except ValueError:
        limite = 20
    return jsonify({"itens": ler_historico(CAMINHO_HISTORICO, limite=limite)})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)