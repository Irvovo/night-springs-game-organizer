"""
Night Springs — Game Organizer
================================
Aplicação Flask para organizar coleções de jogos.
Tema: Alan Wake 2
Disciplina: Tópicos Especiais — Python & SGBD
Desenvolvedor: Irving Lucas Marinho
"""

import json
import zipfile
import io
import os
import requests
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, send_file, jsonify
)

import database as db

# ─── Configuração ─────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "nightsprings-alan-wake-2-secret-key-2025"

# Listas de opções para o formulário
GENRES = [
    "Ação", "Aventura", "RPG", "Estratégia", "Simulação",
    "Esportes", "Terror", "Plataforma", "Puzzle", "FPS",
    "Mundo Aberto", "Metroidvania", "Roguelike", "Visual Novel", "Outro"
]
PLATFORMS = [
    "PC (Steam)", "PC (Epic)", "PC (GOG)", "PlayStation 5", "PlayStation 4",
    "Xbox Series X/S", "Xbox One", "Nintendo Switch", "Mobile", "Outro"
]
STATUS_LABELS = {
    "wishlist":    "Lista de Desejos",
    "upcoming":    "Próximos",
    "in_progress": "Em Andamento",
    "completed":   "Zerado",
}
STATUS_ROUTES = {
    "wishlist":    "wishlist",
    "upcoming":    "upcoming",
    "in_progress": "in_progress",
    "completed":   "completed",
}

# Inicializa banco de dados
db.init_db()


# ─── Decorators ───────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Por favor, faça login para acessar o sistema.", "danger")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# ═══════════════════════════════════════════════════════════════════════════════
# 1. LOGIN
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = db.authenticate_user(username, password)
        if user:
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash(f"Bem-vindo de volta, {user['username']}!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Usuário ou senha incorretos.", "danger")

    return render_template("login.html")


# ═══════════════════════════════════════════════════════════════════════════════
# 2. CADASTRO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm", "")

        if not username or not password:
            flash("Preencha todos os campos.", "danger")
        elif password != confirm:
            flash("As senhas não coincidem.", "danger")
        elif len(password) < 4:
            flash("A senha deve ter pelo menos 4 caracteres.", "danger")
        else:
            success = db.create_user(username, password)
            if success:
                flash("Conta criada com sucesso! Faça login.", "success")
                return redirect(url_for("login"))
            else:
                flash("Este nome de usuário já está em uso.", "danger")

    return render_template("register.html")


# ═══════════════════════════════════════════════════════════════════════════════
# 3. LOGOUT
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/logout")
def logout():
    session.clear()
    flash("Sessão encerrada.", "info")
    return redirect(url_for("login"))


# ═══════════════════════════════════════════════════════════════════════════════
# 4. DASHBOARD / MENU
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/menu")
@login_required
def dashboard():
    stats = db.get_game_stats(session["user_id"])
    return render_template("menu.html",
                           username=session["username"],
                           stats=stats)


# ═══════════════════════════════════════════════════════════════════════════════
# 5. LISTA DE DESEJOS
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/wishlist")
@login_required
def wishlist():
    games = db.get_games_by_status(session["user_id"], "wishlist")
    return render_template("game_list.html",
                           games=games,
                           page_title="Lista de Desejos",
                           page_icon="🛒",
                           page_desc="Jogos que você quer comprar",
                           current_status="wishlist",
                           status_labels=STATUS_LABELS)


# ═══════════════════════════════════════════════════════════════════════════════
# 6. PRÓXIMOS PARA JOGAR
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/upcoming")
@login_required
def upcoming():
    games = db.get_games_by_status(session["user_id"], "upcoming")
    return render_template("game_list.html",
                           games=games,
                           page_title="Próximos para Jogar",
                           page_icon="⏳",
                           page_desc="Fila de espera",
                           current_status="upcoming",
                           status_labels=STATUS_LABELS)


# ═══════════════════════════════════════════════════════════════════════════════
# 7. EM ANDAMENTO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/in-progress")
@login_required
def in_progress():
    games = db.get_games_by_status(session["user_id"], "in_progress")
    return render_template("game_list.html",
                           games=games,
                           page_title="Em Andamento",
                           page_icon="🎮",
                           page_desc="Jogando agora",
                           current_status="in_progress",
                           status_labels=STATUS_LABELS)


# ═══════════════════════════════════════════════════════════════════════════════
# 8. ZERADOS
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/completed")
@login_required
def completed():
    games = db.get_games_by_status(session["user_id"], "completed")
    return render_template("game_list.html",
                           games=games,
                           page_title="Zerados",
                           page_icon="✅",
                           page_desc="Conquistas desbloqueadas",
                           current_status="completed",
                           status_labels=STATUS_LABELS)


# ═══════════════════════════════════════════════════════════════════════════════
# 9. DETALHE DO JOGO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/game/<int:game_id>")
@login_required
def game_detail(game_id):
    game = db.get_game_by_id(game_id, session["user_id"])
    if not game:
        flash("Jogo não encontrado.", "danger")
        return redirect(url_for("dashboard"))
    return render_template("game_detail.html",
                           game=game,
                           status_labels=STATUS_LABELS,
                           status_route=STATUS_ROUTES.get(game["status"], "dashboard"))


# ═══════════════════════════════════════════════════════════════════════════════
# 10. ADICIONAR JOGO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/game/add", methods=["GET", "POST"])
@login_required
def add_game():
    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        genre       = request.form.get("genre", "")
        platform    = request.form.get("platform", "")
        cover_url   = request.form.get("cover_url", "").strip()
        description = request.form.get("description", "").strip()
        status      = request.form.get("status", "wishlist")
        rating      = int(request.form.get("rating", 0) or 0)
        notes       = request.form.get("notes", "").strip()

        if not title:
            flash("O título é obrigatório.", "danger")
        else:
            db.create_game(session["user_id"], title, genre, platform,
                           cover_url, description, status, rating, notes)
            flash(f"'{title}' adicionado com sucesso!", "success")
            return redirect(url_for(STATUS_ROUTES.get(status, "dashboard")))

    default_status = request.args.get("status", "wishlist")
    return render_template("game_form.html",
                           game=None,
                           genres=GENRES,
                           platforms=PLATFORMS,
                           default_status=default_status)


# ═══════════════════════════════════════════════════════════════════════════════
# 11. EDITAR JOGO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/game/<int:game_id>/edit", methods=["GET", "POST"])
@login_required
def edit_game(game_id):
    game = db.get_game_by_id(game_id, session["user_id"])
    if not game:
        flash("Jogo não encontrado.", "danger")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        title       = request.form.get("title", "").strip()
        genre       = request.form.get("genre", "")
        platform    = request.form.get("platform", "")
        cover_url   = request.form.get("cover_url", "").strip()
        description = request.form.get("description", "").strip()
        status      = request.form.get("status", game["status"])
        rating      = int(request.form.get("rating", 0) or 0)
        notes       = request.form.get("notes", "").strip()

        if not title:
            flash("O título é obrigatório.", "danger")
        else:
            db.update_game(game_id, session["user_id"], title, genre, platform,
                           cover_url, description, status, rating, notes)
            flash(f"'{title}' atualizado com sucesso!", "success")
            return redirect(url_for("game_detail", game_id=game_id))

    return render_template("game_form.html",
                           game=game,
                           genres=GENRES,
                           platforms=PLATFORMS,
                           default_status=game["status"])


# ═══════════════════════════════════════════════════════════════════════════════
# 12. EXCLUIR JOGO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/game/<int:game_id>/delete", methods=["POST"])
@login_required
def delete_game(game_id):
    game = db.get_game_by_id(game_id, session["user_id"])
    if game:
        db.delete_game(game_id, session["user_id"])
        flash(f"'{game['title']}' removido.", "info")
    return redirect(url_for("dashboard"))


# ═══════════════════════════════════════════════════════════════════════════════
# 13. MUDAR STATUS RÁPIDO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/game/<int:game_id>/status", methods=["POST"])
@login_required
def quick_status(game_id):
    game = db.get_game_by_id(game_id, session["user_id"])
    if game:
        new_status = request.form.get("status", game["status"])
        db.update_game(game_id, session["user_id"],
                       game["title"], game["genre"], game["platform"],
                       game["cover_url"], game["description"],
                       new_status, game["rating"], game["notes"])
        flash(f"Status de '{game['title']}' alterado para {STATUS_LABELS[new_status]}.", "success")
    return redirect(url_for("game_detail", game_id=game_id))


# ═══════════════════════════════════════════════════════════════════════════════
# 14. IMPORTAR JOGOS (RAWG API via Requests)
# ═══════════════════════════════════════════════════════════════════════════════
RAWG_BASE = "https://api.rawg.io/api"
# API key pública de demonstração (gratuita, sem cadastro necessário no RAWG free tier)
RAWG_KEY  = "3287b5f951e940f89e8c2c8bcd9a0e90"  # chave demo pública RAWG

def fetch_games_from_rawg(query, count=10):
    """Busca jogos na RAWG API usando o módulo Requests."""
    url = f"{RAWG_BASE}/games"
    params = {
        "key": RAWG_KEY,
        "search": query,
        "page_size": count,
        "ordering": "-rating",
    }
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    results = []
    for item in data.get("results", []):
        genres    = ", ".join(g["name"] for g in item.get("genres", []))[:60]
        platforms = ", ".join(p["platform"]["name"] for p in item.get("platforms", []) or [])[:60]
        results.append({
            "title":           item.get("name", ""),
            "genre":           genres,
            "platform":        platforms,
            "description":     item.get("slug", ""),
            "release_date":    item.get("released", ""),
            "rating_external": item.get("rating", 0),
            "source_url":      f"https://rawg.io/games/{item.get('slug', '')}",
        })
    return results


@app.route("/import", methods=["GET", "POST"])
@login_required
def import_games():
    search_results = None
    search_error   = None
    last_query     = None

    # Recuperar resultados da sessão para o botão "Salvar"
    if "pending_import" in session:
        search_results = session["pending_import"]
        last_query     = session.get("last_query", "")

    if request.method == "POST":
        action = request.form.get("action")
        query  = request.form.get("query", "").strip()
        count  = int(request.form.get("count", 10))

        if action == "search":
            if not query:
                flash("Digite um termo para buscar.", "danger")
            else:
                try:
                    search_results = fetch_games_from_rawg(query, count)
                    session["pending_import"] = search_results
                    session["last_query"]     = query
                    last_query = query
                    if not search_results:
                        flash("Nenhum jogo encontrado para esta busca.", "info")
                except requests.exceptions.RequestException as e:
                    search_error = f"Erro ao conectar com a API: {str(e)}"
                    session.pop("pending_import", None)

        elif action == "save":
            pending = session.pop("pending_import", [])
            session.pop("last_query", None)
            if pending:
                db.save_imported_games(session["user_id"], pending)
                flash(f"{len(pending)} jogos importados e salvos com sucesso!", "success")
            return redirect(url_for("import_games"))

    imported = db.get_imported_games(session["user_id"])
    return render_template("import.html",
                           search_results=search_results,
                           search_error=search_error,
                           imported=imported,
                           last_query=last_query)


# ═══════════════════════════════════════════════════════════════════════════════
# 15. EXCLUIR JOGO IMPORTADO
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/import/<int:game_id>/delete", methods=["POST"])
@login_required
def delete_imported(game_id):
    db.delete_imported_game(game_id, session["user_id"])
    flash("Jogo importado removido.", "info")
    return redirect(url_for("import_games"))


# ═══════════════════════════════════════════════════════════════════════════════
# 16. EXPORTAR DADOS (página)
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/export")
@login_required
def export_data():
    data       = db.get_all_data_for_export(session["user_id"])
    game_count = len(data["games"])
    imp_count  = len(data["imported_games"])
    preview    = json.dumps(data, ensure_ascii=False, indent=2)[:2000]
    if len(json.dumps(data)) > 2000:
        preview += "\n\n... [truncado para visualização]"
    return render_template("export.html",
                           game_count=game_count,
                           imported_count=imp_count,
                           preview_json=preview)


# ═══════════════════════════════════════════════════════════════════════════════
# 17. DOWNLOAD ZIP
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/export/download")
@login_required
def download_export():
    data = db.get_all_data_for_export(session["user_id"])

    # Cria ZIP em memória
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        # user.json
        zf.writestr("user.json",
                    json.dumps(data["user"], ensure_ascii=False, indent=2))
        # games.json
        zf.writestr("games.json",
                    json.dumps(data["games"], ensure_ascii=False, indent=2))
        # imported_games.json
        zf.writestr("imported_games.json",
                    json.dumps(data["imported_games"], ensure_ascii=False, indent=2))

    zip_buffer.seek(0)
    username = session.get("username", "user")
    filename = f"night_springs_{username}_backup.zip"

    return send_file(
        zip_buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name=filename
    )


# ═══════════════════════════════════════════════════════════════════════════════
# 18. SOBRE
# ═══════════════════════════════════════════════════════════════════════════════
@app.route("/about")
@login_required
def about():
    return render_template("about.html")


# ─── Inicialização ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  NIGHT SPRINGS — Game Organizer")
    print("  Tema: Alan Wake 2")
    print("  Acesse: http://127.0.0.1:5000")
    print("=" * 60)
    app.run(debug=True, host="127.0.0.1", port=5000)
