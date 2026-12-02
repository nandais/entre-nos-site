import os
import re
import sqlite3
import uuid
from datetime import datetime
from flask import Flask, request, redirect, url_for, session, jsonify, render_template_string, abort

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "entre_nos.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "entre-nos-dev-key-change-before-deploy")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Protótipo demonstrativo: listas simples podem gerar falsos positivos/negativos.
# Amplie e teste os termos com responsabilidade antes de qualquer uso real.
OFENSAS = {
    "idiota", "imbecil", "burro", "burra", " otario ", "otária",
    "babaca", " lixo ", "inútil", "retardado", "retardada"
}
TERMOS_DE_RISCO = {
    "quero me matar", "vou me matar", "suicídio", "suicidio",
    "tirar minha vida", "acabar com minha vida", "me machucar",
    "não quero mais viver", "nao quero mais viver", "me cortar"
}

def conectar():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def iniciar_banco():
    with conectar() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS atendimentos (
                id TEXT PRIMARY KEY,
                estudante_token TEXT NOT NULL,
                ouvinte_token TEXT,
                status TEXT NOT NULL,
                criado_em TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mensagens (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                atendimento_id TEXT NOT NULL,
                autor_token TEXT NOT NULL,
                papel TEXT NOT NULL,
                conteudo TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                FOREIGN KEY(atendimento_id) REFERENCES atendimentos(id) ON DELETE CASCADE
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_mensagens_atendimento ON mensagens(atendimento_id, id)")

def novo_token():
    if "anon_token" not in session:
        session["anon_token"] = uuid.uuid4().hex
    return session["anon_token"]

def moderar(texto):
    normalizado = re.sub(r"\s+", " ", texto.lower()).strip()
    if any(termo.strip() in f" {normalizado} " for termo in OFENSAS):
        return "abuso"
    if any(termo in normalizado for termo in TERMOS_DE_RISCO):
        return "risco"
    return "ok"

def atendimento_do_usuario(conn, token):
    return conn.execute("""
        SELECT * FROM atendimentos
        WHERE estudante_token = ? OR ouvinte_token = ?
        ORDER BY criado_em DESC LIMIT 1
    """, (token, token)).fetchone()

def layout(conteudo, titulo="Entre Nós"):
    return render_template_string(BASE, conteudo=conteudo, titulo=titulo)

BASE = """
<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ titulo }} | Entre Nós</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
:root{--ink:#20332d;--muted:#6c7c75;--green:#246b50;--green2:#dcefe5;--cream:#f7f8f3;--line:#e4eae4;--white:#fff;--red:#a83232}
*{box-sizing:border-box}body{margin:0;background:var(--cream);color:var(--ink);font-family:'DM Sans',sans-serif}
header{height:76px;display:flex;align-items:center;justify-content:space-between;padding:0 max(6vw,22px);background:#fff;border-bottom:1px solid var(--line)}
.brand{font:800 23px Manrope,sans-serif;letter-spacing:-1px;color:var(--green)}.brand span{color:#9bbda8}
.header-note{font-size:12px;color:var(--muted)}
main{max-width:960px;margin:46px auto;padding:0 20px}
h1,h2,h3{font-family:Manrope,sans-serif;letter-spacing:-.7px}
h1{font-size:clamp(32px,5vw,48px);line-height:1.08;margin:12px 0}
p{line-height:1.65;color:var(--muted)}
.eyebrow{color:var(--green);font-size:12px;font-weight:700;letter-spacing:1.8px;text-transform:uppercase}
.card{background:#fff;border:1px solid var(--line);border-radius:22px;padding:30px;box-shadow:0 12px 35px #244d3510}
.hero{max-width:690px;margin:30px auto 22px;text-align:center}.hero p{max-width:570px;margin:16px auto 24px}
.pill{display:inline-block;background:var(--green2);color:var(--green);padding:7px 12px;border-radius:30px;font-size:12px;font-weight:700}
.roles{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:26px}
.role{border:1px solid var(--line);border-radius:18px;padding:23px;text-align:left;background:#fff}
.role h3{margin:10px 0 4px}.role p{font-size:14px;min-height:48px}
button,.btn{border:0;border-radius:12px;background:var(--green);color:white;padding:13px 18px;font:700 14px 'DM Sans';cursor:pointer;text-decoration:none;display:inline-block}
button:hover,.btn:hover{background:#19543d}.btn.secondary,button.secondary{background:#edf4ef;color:var(--green)}
.small{font-size:12px}.notice{background:#f0f6f1;border-left:4px solid var(--green);padding:13px 16px;border-radius:8px;font-size:13px;color:#42584c}
.warning{background:#fff1ed;border:1px solid #f1c9be;color:#7f3026;padding:16px;border-radius:12px;margin:14px 0}
.warning a{color:#7f3026;font-weight:700}
.chat-wrap{max-width:760px;margin:auto}.chat-head{display:flex;justify-content:space-between;gap:12px;align-items:center;margin-bottom:18px}
.messages{height:430px;overflow:auto;background:#fff;border:1px solid var(--line);border-radius:18px;padding:18px}
.msg{max-width:82%;padding:11px 14px;border-radius:14px;margin:9px 0;background:#f0f3ef;overflow-wrap:anywhere}
.msg.mine{margin-left:auto;background:#dcefe5}.meta{font-size:10px;color:#718078;margin-bottom:4px}
form.send{display:flex;gap:10px;margin-top:12px}input[type=text]{flex:1;min-width:0;border:1px solid var(--line);border-radius:12px;padding:14px;font:14px 'DM Sans';outline-color:var(--green)}
footer{text-align:center;color:#87958d;font-size:11px;padding:35px 15px}
@media(max-width:600px){.roles{grid-template-columns:1fr}.card{padding:22px}.header-note{display:none}.messages{height:55vh}.chat-head{align-items:flex-start;flex-direction:column}}
</style>
</head>
<body>
<header><div class="brand">entre <span>nós.</span></div><div class="header-note">Um espaço de escuta, respeito e acolhimento</div></header>
<main>{{ conteudo|safe }}</main>
<footer>Entre Nós · Protótipo acadêmico de apoio entre pares · IFPI Campus Piripiri</footer>
</body></html>
"""

HOME = """
<section class="hero">
 <span class="pill">VOCÊ NÃO PRECISA PASSAR POR TUDO SÓ</span>
 <h1>Às vezes, tudo o que precisamos é de alguém que escute.</h1>
 <p>Um espaço anônimo para compartilhar o que está sentindo e encontrar uma escuta acolhedora, sem julgamentos.</p>
 <div class="notice" style="text-align:left">Sua identidade não é solicitada. Use este espaço com respeito. O Entre Nós é um protótipo de apoio entre colegas e não substitui atendimento psicológico ou serviços de emergência.</div>
</section>
<section class="card" style="max-width:720px;margin:auto">
 <h2 style="margin-top:0">Como você quer participar?</h2>
 <p>Escolha como deseja contribuir nesta conversa.</p>
 <div class="roles">
  <div class="role"><div style="font-size:27px">☁️</div><h3>Quero conversar</h3><p>Compartilhe o que está sentindo com alguém disposto a ouvir.</p>
   <form method="post" action="{{ url_for('entrar_estudante') }}"><button type="submit">Buscar acolhimento</button></form>
  </div>
  <div class="role"><div style="font-size:27px">🌱</div><h3>Quero acolher</h3><p>Ofereça atenção, respeito e uma escuta sem julgamentos.</p>
   <form method="post" action="{{ url_for('entrar_ouvinte') }}"><button class="secondary" type="submit">Ser ouvinte</button></form>
  </div>
 </div>
</section>
"""

WAITING = """
<div class="card" style="max-width:620px;margin:55px auto;text-align:center">
 <span style="font-size:38px">🌿</span><h1 style="font-size:32px">Estamos procurando alguém para ouvir você.</h1>
 <p>Seu espaço anônimo está reservado. Assim que um ouvinte entrar, a conversa poderá começar.</p>
 <p class="small">Código temporário da sessão: <strong>{{ codigo }}</strong></p>
 <p class="small">Esta página verifica automaticamente se alguém entrou.</p>
 <a class="btn secondary" href="{{ url_for('inicio') }}">Voltar ao início</a>
</div>
<script>
const id={{ atendimento_id|tojson }};
async function verificar(){try{const r=await fetch('/status/'+id);const d=await r.json();if(d.status==='ativa'){location.href='/conversa/'+id;}}catch(e){}}
setInterval(verificar,2500);
</script>
"""

CHAT = """
<div class="chat-wrap">
 <div class="chat-head"><div><span class="pill">CONVERSA ANÔNIMA</span><h1 style="font-size:30px;margin:10px 0 2px">Um espaço entre nós.</h1><p style="margin:0">Você está conversando como <strong>{{ papel }}</strong>.</p></div>
 <form method="post" action="{{ url_for('encerrar', atendimento_id=atendimento_id) }}" onsubmit="return confirm('Encerrar e apagar o histórico desta conversa?')"><button class="secondary" type="submit">Encerrar conversa</button></form></div>
 <div class="notice">Escute com respeito. Evite julgamentos, cobranças ou promessas que não possa cumprir.</div>
 <div id="alerta"></div>
 <div id="messages" class="messages" aria-live="polite"></div>
 <form class="send" id="form-msg"><input id="texto" type="text" maxlength="1000" placeholder="Escreva sua mensagem..." autocomplete="off" required><button type="submit">Enviar</button></form>
 <p class="small">As mensagens ficam disponíveis somente durante esta sessão e são apagadas quando ela é encerrada.</p>
</div>
<script>
const atendimento={{ atendimento_id|tojson }};
let ultima=0;
async function carregar(){try{const r=await fetch('/mensagens/'+atendimento);if(!r.ok)return;const dados=await r.json();const area=document.getElementById('messages');for(const m of dados.mensagens){if(m.id>ultima){const div=document.createElement('div');div.className='msg'+(m.minha?' mine':'');const meta=document.createElement('div');meta.className='meta';meta.textContent=m.papel+' · '+m.hora;const corpo=document.createElement('div');corpo.textContent=m.conteudo;div.append(meta,corpo);area.appendChild(div);ultima=m.id;}}area.scrollTop=area.scrollHeight;if(dados.status==='encerrada'){document.getElementById('alerta').innerHTML='<div class="warning">Esta conversa foi encerrada.</div>';document.getElementById('form-msg').style.display='none';}}catch(e){}}
document.getElementById('form-msg').addEventListener('submit',async e=>{e.preventDefault();const campo=document.getElementById('texto');const texto=campo.value.trim();if(!texto)return;const r=await fetch('/enviar/'+atendimento,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({texto})});const d=await r.json();if(d.tipo==='abuso'){document.getElementById('alerta').innerHTML='<div class="warning">Sua mensagem não foi enviada porque nosso filtro identificou linguagem ofensiva. Vamos manter este espaço respeitoso.</div>';}else if(d.tipo==='risco'){document.getElementById('alerta').innerHTML='<div class="warning"><strong>Você merece apoio agora.</strong><br>Se estiver em sofrimento intenso ou em risco, procure ajuda de uma pessoa de confiança e de um serviço profissional. O CVV oferece apoio emocional gratuito, 24 horas, pelo telefone <strong>188</strong> ou pelo <a href="https://cvv.org.br" target="_blank" rel="noopener">chat em cvv.org.br</a>. Em perigo imediato, procure o serviço de emergência da sua região.</div>';}else if(!d.ok){document.getElementById('alerta').innerHTML='<div class="warning">Não foi possível enviar. A conversa pode ter sido encerrada.</div>';}else{campo.value='';}carregar();});
carregar();setInterval(carregar,1800);
</script>
"""

@app.route("/")
def inicio():
    # Um navegador não deve manter um atendimento antigo ao voltar à página inicial.
    return layout(render_template_string(HOME), "Início")

@app.post("/estudante")
def entrar_estudante():
    token = novo_token()
    with conectar() as conn:
        atual = atendimento_do_usuario(conn, token)
        if atual:
            conn.execute("DELETE FROM atendimentos WHERE id=?", (atual["id"],))
        atendimento_id = uuid.uuid4().hex[:12]
        conn.execute("INSERT INTO atendimentos VALUES (?, ?, NULL, 'aguardando', ?)",
                     (atendimento_id, token, datetime.now().isoformat(timespec="seconds")))
    session["atendimento_id"] = atendimento_id
    session["papel"] = "Estudante"
    return redirect(url_for("aguardando", atendimento_id=atendimento_id))

@app.post("/ouvinte")
def entrar_ouvinte():
    token = novo_token()
    with conectar() as conn:
        atual = atendimento_do_usuario(conn, token)
        if atual:
            conn.execute("DELETE FROM atendimentos WHERE id=?", (atual["id"],))
        fila = conn.execute("SELECT * FROM atendimentos WHERE status='aguardando' AND ouvinte_token IS NULL ORDER BY criado_em LIMIT 1").fetchone()
        if not fila:
            return layout("""<div class="card" style="max-width:600px;margin:50px auto;text-align:center"><h1>Ninguém está aguardando agora.</h1><p>Volte em alguns instantes para oferecer acolhimento.</p><a class="btn" href="/">Voltar</a></div>""")
        conn.execute("UPDATE atendimentos SET ouvinte_token=?, status='ativa' WHERE id=?", (token, fila["id"]))
        atendimento_id = fila["id"]
    session["atendimento_id"] = atendimento_id
    session["papel"] = "Ouvinte"
    return redirect(url_for("conversa", atendimento_id=atendimento_id))

@app.get("/aguardando/<atendimento_id>")
def aguardando(atendimento_id):
    token = session.get("anon_token")
    with conectar() as conn:
        item = conn.execute("SELECT * FROM atendimentos WHERE id=? AND estudante_token=?", (atendimento_id, token)).fetchone()
    if not item:
        return redirect(url_for("inicio"))
    return layout(render_template_string(WAITING, atendimento_id=atendimento_id, codigo=atendimento_id), "Aguardando")

@app.get("/status/<atendimento_id>")
def status(atendimento_id):
    token = session.get("anon_token")
    with conectar() as conn:
        item = conn.execute("SELECT status, estudante_token FROM atendimentos WHERE id=?", (atendimento_id,)).fetchone()
    if not item or item["estudante_token"] != token:
        return jsonify({"status":"indisponivel"}), 404
    return jsonify({"status":item["status"]})

def autorizado(conn, atendimento_id, token):
    return conn.execute("SELECT * FROM atendimentos WHERE id=? AND (estudante_token=? OR ouvinte_token=?)",
                        (atendimento_id, token, token)).fetchone()

@app.get("/conversa/<atendimento_id>")
def conversa(atendimento_id):
    token = session.get("anon_token")
    with conectar() as conn:
        item = autorizado(conn, atendimento_id, token)
    if not item:
        return redirect(url_for("inicio"))
    papel = "Estudante" if item["estudante_token"] == token else "Ouvinte"
    session["atendimento_id"] = atendimento_id
    session["papel"] = papel
    return layout(render_template_string(CHAT, atendimento_id=atendimento_id, papel=papel), "Conversa")

@app.get("/mensagens/<atendimento_id>")
def mensagens(atendimento_id):
    token = session.get("anon_token")
    with conectar() as conn:
        item = autorizado(conn, atendimento_id, token)
        if not item:
            return jsonify({"erro":"não autorizado"}), 403
        rows = conn.execute("SELECT * FROM mensagens WHERE atendimento_id=? ORDER BY id", (atendimento_id,)).fetchall()
    resultado = []
    for m in rows:
        try:
            hora = datetime.fromisoformat(m["criado_em"]).strftime("%H:%M")
        except ValueError:
            hora = ""
        resultado.append({"id":m["id"], "papel":m["papel"], "conteudo":m["conteudo"],
                          "hora":hora, "minha":m["autor_token"] == token})
    return jsonify({"mensagens":resultado, "status":item["status"]})

@app.post("/enviar/<atendimento_id>")
def enviar(atendimento_id):
    token = session.get("anon_token")
    dados = request.get_json(silent=True) or {}
    texto = str(dados.get("texto", "")).strip()
    if not texto or len(texto) > 1000:
        return jsonify({"ok":False, "tipo":"invalida"}), 400
    tipo = moderar(texto)
    if tipo == "abuso":
        return jsonify({"ok":False, "tipo":"abuso"})
    with conectar() as conn:
        item = autorizado(conn, atendimento_id, token)
        if not item or item["status"] != "ativa":
            return jsonify({"ok":False, "tipo":"encerrada"}), 403
        papel = "Estudante" if item["estudante_token"] == token else "Ouvinte"
        conn.execute("INSERT INTO mensagens (atendimento_id, autor_token, papel, conteudo, criado_em) VALUES (?, ?, ?, ?, ?)",
                     (atendimento_id, token, papel, texto, datetime.now().isoformat(timespec="seconds")))
    return jsonify({"ok":True, "tipo":tipo})

@app.post("/encerrar/<atendimento_id>")
def encerrar(atendimento_id):
    token = session.get("anon_token")
    with conectar() as conn:
        item = autorizado(conn, atendimento_id, token)
        if item:
            # A exclusão em cascata remove todas as mensagens do atendimento.
            conn.execute("DELETE FROM atendimentos WHERE id=?", (atendimento_id,))
    session.pop("atendimento_id", None)
    session.pop("papel", None)
    return redirect(url_for("inicio"))

@app.errorhandler(404)
def nao_encontrado(_):
    return layout("""<div class="card"><h1>Página não encontrada</h1><a class="btn" href="/">Voltar ao início</a></div>"""), 404

if __name__ == "__main__":
    iniciar_banco()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
