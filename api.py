import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)
qr_state = {
    "status": "aguardando_inicializacao",
    "qr_text": None,
    "qr_data_url": None,
    "updated_at": None,
    "message": "Bot ainda nao publicou um QR."
}


@app.get("/health")
def health_check():
    return jsonify({"status": "ok"})


@app.get("/qr")
def obter_qr():
    return jsonify(qr_state)


@app.get("/qr/view")
def visualizar_qr():
    if not qr_state["qr_data_url"]:
        return (
            """
            <html>
                <head>
                    <meta charset="utf-8" />
                    <meta http-equiv="refresh" content="5" />
                    <title>Conectar WhatsApp</title>
                    <style>
                        :root {
                            --bg: #f4efe7;
                            --panel: #fffaf3;
                            --text: #1f2a1f;
                            --muted: #5f6b5f;
                            --accent: #1f8f5f;
                            --border: #d9d0c3;
                        }
                        body {
                            margin: 0;
                            min-height: 100vh;
                            display: grid;
                            place-items: center;
                            background:
                                radial-gradient(circle at top, #fffdf8 0%, var(--bg) 55%),
                                linear-gradient(135deg, #efe4d1, #f7f2ea);
                            color: var(--text);
                            font-family: "Segoe UI", Arial, sans-serif;
                        }
                        .card {
                            width: min(92vw, 520px);
                            padding: 32px;
                            border: 1px solid var(--border);
                            border-radius: 24px;
                            background: var(--panel);
                            box-shadow: 0 20px 60px rgba(53, 41, 24, 0.12);
                        }
                        .badge {
                            display: inline-block;
                            padding: 8px 12px;
                            border-radius: 999px;
                            background: #e6f6ee;
                            color: var(--accent);
                            font-size: 14px;
                            font-weight: 700;
                            letter-spacing: 0.04em;
                            text-transform: uppercase;
                        }
                        h1 {
                            margin: 18px 0 12px;
                            font-size: 34px;
                            line-height: 1.05;
                        }
                        p {
                            margin: 0;
                            color: var(--muted);
                            line-height: 1.6;
                            font-size: 16px;
                        }
                    </style>
                </head>
                <body>
                    <section class="card">
                        <span class="badge">Aguardando QR</span>
                        <h1>Conexao ainda nao iniciada</h1>
                        <p>O bot ainda nao gerou um QR valido. Esta pagina atualiza automaticamente a cada 5 segundos.</p>
                    </section>
                </body>
            </html>
            """,
            200,
            {"Content-Type": "text/html; charset=utf-8"},
        )

    html = f"""
    <html>
        <head>
            <meta charset="utf-8" />
            <meta http-equiv="refresh" content="5" />
            <meta name="viewport" content="width=device-width, initial-scale=1" />
            <title>Conectar WhatsApp</title>
            <style>
                :root {{
                    --bg: #f4efe7;
                    --panel: rgba(255, 250, 243, 0.96);
                    --text: #1f2a1f;
                    --muted: #5f6b5f;
                    --accent: #1f8f5f;
                    --border: #d9d0c3;
                }}
                * {{
                    box-sizing: border-box;
                }}
                body {{
                    margin: 0;
                    min-height: 100vh;
                    display: grid;
                    place-items: center;
                    padding: 20px;
                    background:
                        radial-gradient(circle at top, #fffdf8 0%, var(--bg) 55%),
                        linear-gradient(135deg, #efe4d1, #f7f2ea);
                    color: var(--text);
                    font-family: "Segoe UI", Arial, sans-serif;
                }}
                .card {{
                    width: min(96vw, 980px);
                    display: grid;
                    grid-template-columns: minmax(280px, 380px) minmax(280px, 1fr);
                    gap: 28px;
                    padding: 28px;
                    border: 1px solid var(--border);
                    border-radius: 28px;
                    background: var(--panel);
                    box-shadow: 0 20px 60px rgba(53, 41, 24, 0.12);
                }}
                .qr-box {{
                    display: grid;
                    place-items: center;
                    padding: 20px;
                    border-radius: 24px;
                    background: #ffffff;
                    border: 1px solid #eee4d8;
                }}
                img {{
                    width: 100%;
                    max-width: 320px;
                    height: auto;
                    display: block;
                }}
                .badge {{
                    display: inline-block;
                    padding: 8px 12px;
                    border-radius: 999px;
                    background: #e6f6ee;
                    color: var(--accent);
                    font-size: 14px;
                    font-weight: 700;
                    letter-spacing: 0.04em;
                    text-transform: uppercase;
                }}
                h1 {{
                    margin: 18px 0 12px;
                    font-size: clamp(30px, 4vw, 52px);
                    line-height: 0.98;
                }}
                .lead {{
                    margin: 0 0 18px;
                    color: var(--muted);
                    line-height: 1.6;
                    font-size: 17px;
                }}
                .steps {{
                    display: grid;
                    gap: 12px;
                    margin: 24px 0;
                }}
                .step {{
                    padding: 14px 16px;
                    border-radius: 18px;
                    border: 1px solid #eadfce;
                    background: #fffdf9;
                    color: var(--text);
                    line-height: 1.5;
                }}
                .meta {{
                    margin-top: 18px;
                    padding-top: 18px;
                    border-top: 1px solid #eadfce;
                    color: var(--muted);
                    font-size: 14px;
                    line-height: 1.6;
                }}
                .hint {{
                    margin-top: 12px;
                    color: var(--muted);
                    font-size: 14px;
                }}
                @media (max-width: 780px) {{
                    .card {{
                        grid-template-columns: 1fr;
                    }}
                }}
            </style>
        </head>
        <body>
            <section class="card">
                <div class="qr-box">
                    <img src="{qr_state["qr_data_url"]}" alt="QR do WhatsApp" />
                </div>
                <div>
                    <span class="badge">{qr_state["status"]}</span>
                    <h1>Conecte seu WhatsApp</h1>
                    <p class="lead">{qr_state["message"] or "Escaneie o QR abaixo para autenticar a sessao."}</p>
                    <div class="steps">
                        <div class="step">1. Abra o WhatsApp no celular.</div>
                        <div class="step">2. Toque em <strong>Aparelhos conectados</strong>.</div>
                        <div class="step">3. Toque em <strong>Conectar um aparelho</strong>.</div>
                        <div class="step">4. Escaneie este QR code.</div>
                    </div>
                    <div class="meta">
                        <div>Status atual: {qr_state["status"]}</div>
                        <div>Atualizado em: {qr_state["updated_at"]}</div>
                        <div>Esta pagina atualiza automaticamente a cada 5 segundos.</div>
                    </div>
                    <div class="hint">
                        Assim que a autenticacao terminar, o QR desaparece e o status muda para conectado.
                    </div>
                </div>
            </section>
        </body>
    </html>
    """
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.post("/bot/qr")
def atualizar_qr():
    dados = request.get_json(silent=True) or {}

    qr_state["status"] = str(dados.get("status", "desconhecido")).strip() or "desconhecido"
    qr_state["qr_text"] = dados.get("qr_text")
    qr_state["qr_data_url"] = dados.get("qr_data_url")
    qr_state["message"] = str(dados.get("message", "")).strip() or None
    qr_state["updated_at"] = datetime.now(timezone.utc).isoformat()

    return jsonify({"status": "ok"})


@app.post("/mensagem")
def receber_mensagem():
    dados = request.get_json(silent=True) or {}

    usuario = str(dados.get("usuario", "")).strip()
    mensagem = str(dados.get("mensagem", "")).strip()

    if not usuario or not mensagem:
        return (
            jsonify(
                {
                    "erro": "Os campos 'usuario' e 'mensagem' sao obrigatorios."
                }
            ),
            400,
        )

    print(f"Mensagem recebida de {usuario}: {mensagem}")

    resposta = f"Python recebeu sua mensagem: {mensagem}"
    return jsonify({"resposta": resposta})


if __name__ == "__main__":
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "5000"))
    app.run(host=host, port=port)
