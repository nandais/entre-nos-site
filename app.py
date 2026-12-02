import os, re, sqlite3, uuid
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, session, redirect, url_for

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "entre_nos.db")
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "troque-esta-chave-antes-de-publicar")

ABUSO = {"idiota", "imbecil", "babaca", "burro", "burra", "retardado", "retardada", "inutil", "inútil"}
RISCO = ["quero me matar", "vou me matar", "suicídio", "suicidio", "tirar minha vida",
         "acabar com minha vida", "não quero mais viver", "nao quero mais viver",
         "quero morrer", "me machucar", "me cortar"]
ALERTA = ("Você merece apoio. Procure agora uma pessoa adulta/de confiança e ajuda profissional. "
          "O CVV oferece apoio emocional gratuito, 24 horas, pelo telefone 188 ou pelo chat em "
          '<a href="https://cvv.org.br" target="_blank" rel="noopener">cvv.org.br</a>. '
          "Em perigo imediato, procure o serviço de emergência da sua região.")

def conectar():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def agora():
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"

def iniciar_banco():
    with conectar() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS atendimentos(
            id TEXT PRIMARY KEY, estudante TEXT NOT NULL, ouvinte TEXT,
            status TEXT NOT NULL, criado TEXT NOT NULL, atualizado TEXT NOT NULL)""")
        c.execute("""CREATE TABLE IF NOT EXISTS mensagens(
            id INTEGER PRIMARY KEY AUTOINCREMENT, atendimento TEXT NOT NULL,
            autor TEXT NOT NULL, papel TEXT NOT NULL, texto TEXT NOT NULL, criado TEXT NOT NULL,
            FOREIGN KEY(atendimento) REFERENCES atendimentos(id) ON DELETE CASCADE)""")
        c.execute("""CREATE TABLE IF NOT EXISTS avaliacoes(
            id INTEGER PRIMARY KEY AUTOINCREMENT, atendimento TEXT NOT NULL,
            ajudou INTEGER NOT NULL, criado TEXT NOT NULL)""")
        c.execute("CREATE INDEX IF NOT EXISTS fila_idx ON atendimentos(status, criado)")
        c.execute("CREATE INDEX IF NOT EXISTS msg_idx ON mensagens(atendimento, id)")

def limpar_expirados():
    limite = (datetime.utcnow() - timedelta(hours=12)).replace(microsecond=0).isoformat() + "Z"
    with conectar() as c:
        c.execute("DELETE FROM atendimentos WHERE atualizado < ?", (limite,))

def usuario():
    if "token" not in session:
        session["token"] = uuid.uuid4().hex
    return session["token"]

def moderar(texto):
    t = re.sub(r"\s+", " ", texto.casefold()).strip()
    palavras = set(re.findall(r"[a-záàâãéêíóôõúüç]+", t))
    if palavras & ABUSO:
        return "abuso"
    if any(x in t for x in RISCO):
        return "risco"
    return "ok"

def participante(c, sid, token):
    return c.execute("SELECT * FROM atendimentos WHERE id=? AND (estudante=? OR ouvinte=?)",
                     (sid, token, token)).fetchone()

@app.before_request
def rotina():
    limpar_expirados()

@app.get("/")
def inicio():
    return render_template("index.html")

@app.post("/estudante")
def estudante():
    t = usuario()
    with conectar() as c:
        c.execute("DELETE FROM atendimentos WHERE estudante=? OR ouvinte=?", (t, t))
        sid, stamp = uuid.uuid4().hex[:12], agora()
        c.execute("INSERT INTO atendimentos VALUES (?, ?, NULL, 'aguardando', ?, ?)", (sid, t, stamp, stamp))
    return redirect(url_for("aguardando", sid=sid))

@app.post("/ouvinte")
def ouvinte():
    t = usuario()
    with conectar() as c:
        c.execute("DELETE FROM atendimentos WHERE estudante=? OR ouvinte=?", (t, t))
        item = c.execute("SELECT id FROM atendimentos WHERE status='aguardando' AND ouvinte IS NULL ORDER BY criado LIMIT 1").fetchone()
        if not item:
            return render_template("sem_fila.html")
        sid = item["id"]
        c.execute("UPDATE atendimentos SET ouvinte=?, status='ativa', atualizado=? WHERE id=? AND status='aguardando' AND ouvinte IS NULL",
                  (t, agora(), sid))
        confirmado = c.execute("SELECT ouvinte FROM atendimentos WHERE id=?", (sid,)).fetchone()
        if not confirmado or confirmado["ouvinte"] != t:
            return render_template("sem_fila.html")
    session["sid"] = sid
    return redirect(url_for("chat", sid=sid))

@app.get("/aguardando/<sid>")
def aguardando(sid):
    t = usuario()
    with conectar() as c:
        item = c.execute("SELECT id FROM atendimentos WHERE id=? AND estudante=?", (sid, t)).fetchone()
    if not item:
        return redirect(url_for("inicio"))
    return render_template("aguardando.html", sid=sid)

@app.get("/api/status/<sid>")
def status(sid):
    t = usuario()
    with conectar() as c:
        item = c.execute("SELECT status FROM atendimentos WHERE id=? AND estudante=?", (sid, t)).fetchone()
    if not item:
        return jsonify(status="encerrada"), 404
    return jsonify(status=item["status"])

@app.get("/chat/<sid>")
def chat(sid):
    t = usuario()
    with conectar() as c:
        item = participante(c, sid, t)
    if not item or item["status"] != "ativa":
        return redirect(url_for("inicio"))
    papel = "Estudante" if item["estudante"] == t else "Ouvinte"
    session["sid"] = sid
    return render_template("chat.html", sid=sid, papel=papel)

@app.get("/api/mensagens/<sid>")
def mensagens(sid):
    t = usuario()
    with conectar() as c:
        item = participante(c, sid, t)
        if not item:
            return jsonify(erro="não autorizado"), 403
        rows = c.execute("SELECT * FROM mensagens WHERE atendimento=? ORDER BY id", (sid,)).fetchall()
    return jsonify(status=item["status"], mensagens=[
        {"id":m["id"], "papel":m["papel"], "texto":m["texto"],
         "hora":m["criado"][11:16], "minha":m["autor"] == t} for m in rows])

@app.post("/api/mensagens/<sid>")
def enviar(sid):
    t = usuario()
    dados = request.get_json(silent=True) or {}
    texto = str(dados.get("texto", "")).strip()
    if not texto or len(texto) > 1000:
        return jsonify(ok=False, tipo="invalida"), 400
    tipo = moderar(texto)
    if tipo == "abuso":
        return jsonify(ok=False, tipo="abuso", aviso="Mensagem não enviada. Mantenha o respeito e evite ofensas.")
    with conectar() as c:
        item = participante(c, sid, t)
        if not item or item["status"] != "ativa":
            return jsonify(ok=False, tipo="encerrada"), 403
        papel = "Estudante" if item["estudante"] == t else "Ouvinte"
        c.execute("INSERT INTO mensagens(atendimento, autor, papel, texto, criado) VALUES(?,?,?,?,?)",
                  (sid, t, papel, texto, agora()))
        c.execute("UPDATE atendimentos SET atualizado=? WHERE id=?", (agora(), sid))
    if tipo == "risco":
        return jsonify(ok=True, tipo="risco", aviso=ALERTA)
    return jsonify(ok=True, tipo="ok")

@app.post("/encerrar/<sid>")
def encerrar(sid):
    t = usuario()
    with conectar() as c:
        if participante(c, sid, t):
            c.execute("DELETE FROM atendimentos WHERE id=?", (sid,))
    return redirect(url_for("avaliacao", sid=sid))

@app.route("/avaliacao/<sid>", methods=["GET", "POST"])
def avaliacao(sid):
    if request.method == "POST":
        valor = request.form.get("ajudou")
        if valor in ("0", "1"):
            with conectar() as c:
                c.execute("INSERT INTO avaliacoes(atendimento, ajudou, criado) VALUES(?,?,?)", (sid, int(valor), agora()))
        return render_template("obrigado.html")
    return render_template("avaliacao.html")

if __name__ == "__main__":
    iniciar_banco()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
