"""Google Play Books -> Kobo over USB.

Lists the books on the user's Google Play Books shelf 7 (Books API v1),
downloads the new ones, skips duplicates and books already on the Kobo,
and copies them to the Kobo when it is plugged in. Standard library only.
"""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import hashlib
import http.server
import io
import json
import os
import re
import secrets
import shutil
import sqlite3
import string
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from pathlib import Path

SCOPE = "https://www.googleapis.com/auth/books"
SHELF_URL = "https://www.googleapis.com/books/v1/mylibrary/bookshelves/7/volumes"
PAGE = 40
KOBO_FOLDER = "Play Books"
ALLOWED_DOMAINS = ("google.com", "google.pt", "googleusercontent.com", "googleapis.com")
USER_AGENT = "playbooks-kobo/1.0"
MAX_ATTEMPTS = 3
SPACE_MARGIN = 200 * 1024 * 1024
LOCK_STALE_SECONDS = 2 * 3600
FETCH_EVERY = 6 * 3600
FETCH_EVERY_WITH_KOBO = 15 * 60
STOPWORDS = {"de", "da", "do", "das", "dos", "e", "the", "and", "van", "von", "jr"}

STATE_FILE, OUTBOX_DIR, EXCLUDE_FILE, PLAN_FILE, LOG_FILE = "state.json", "outbox", "exclude.txt", "plan.csv", "log.txt"
CATEGORIES_FILE = "categories.json"
LEGACY_NAMES = {"estado.json": STATE_FILE, "a-enviar": OUTBOX_DIR, "nao-enviar.txt": EXCLUDE_FILE,
                "plano.csv": PLAN_FILE, "registo.log": LOG_FILE}

MESSAGES = {
    "status.known": ("already in Play Books at the start (not sent)", "já estavam no Play Books no início (não enviados)"),
    "status.on_kobo": ("already on the Kobo", "já estavam no Kobo"),
    "status.duplicate": ("duplicates in Play Books", "repetidos no Play Books"),
    "status.to_download": ("to download", "por descarregar"),
    "status.pending": ("downloaded, waiting for the Kobo", "descarregados, à espera do Kobo"),
    "status.delivered": ("copied to the Kobo", "copiados para o Kobo"),
    "status.failed": ("failed", "falharam"),
    "status.drm": ("with DRM (not sent)", "com DRM (não enviados)"),
    "status.excluded": ("not to send", "a não enviar"),
    "label.on_kobo": ("already on Kobo", "já no Kobo"),
    "label.duplicate": ("duplicate in Play Books", "repetido no Play Books"),
    "label.to_download": ("missing on Kobo", "falta no Kobo"),
    "label.drm": ("DRM", "com DRM"),
    "label.failed": ("no download link", "sem link"),
    "label.excluded": ("not to send", "não enviar"),
    "csv.header": ("status;title;authors;same book on Kobo;match;id",
                   "estado;título;autores;igual no Kobo;tipo de igualdade;id"),
    "err.no_secret": ("The Google credential is missing at {path}. See the README, step 2.",
                      "Falta a credencial do Google em {path}. Vê o README, passo 2."),
    "err.not_authorized": ("Not authorized yet. Run: python playbooks_kobo.py authorize",
                           "O programa ainda não está autorizado. Corre: python playbooks_kobo.py autorizar"),
    "err.auth_expired": ("Google's authorization expired or was revoked. Run again: python playbooks_kobo.py authorize",
                         "A autorização do Google expirou ou foi retirada. Corre outra vez: python playbooks_kobo.py autorizar"),
    "err.bad_secret": ("{path} does not look like an OAuth client for a desktop app.",
                       "{path} não parece uma credencial OAuth de aplicação para computador."),
    "err.auth_incomplete": ("The authorization was not completed ({reason}).", "A autorização não foi concluída ({reason})."),
    "reason.timeout": ("timed out", "tempo esgotado"),
    "err.running": ("The program is already running in another window.", "O programa já está a correr noutra janela."),
    "err.first_run": (
        "First run: choose how to start.\n"
        "  --start new   send only the books you add to Play Books from now on\n"
        "  --start all   also send the books already in Play Books that are missing on the Kobo",
        "Primeira vez: escolhe como começar.\n"
        "  --inicio novos   envia só os livros que juntares ao Play Books daqui para a frente\n"
        "  --inicio todos   envia também os que já estão no Play Books e faltam no Kobo"),
    "err.start_once": ("--start is only used on the first run.", "O --inicio só se usa na primeira vez."),
    "err.all_needs_kobo": ("To send the missing books, plug in the Kobo first, so the books already on it are not repeated.",
                           "Para enviar os que faltam, liga primeiro o Kobo ao PC, para eu não repetir os que lá estão."),
    "err.space": ("Not enough space on the Kobo: {need} MB needed, {free} MB free. "
                  "Free some space on the Kobo, or mark books not to send, and try again.",
                  "Pouco espaço no Kobo: preciso de {need} MB e há {free} MB livres. "
                  "Liberta espaço no Kobo, ou marca livros para não enviar, e tenta outra vez."),
    "err.categories": ("{path} cannot be read, so the program does not know which books to hold back, "
                       "and sends nothing. Fix the file: if you delete it, the books your categories held back can be sent.",
                       "Não consigo ler o {path}, por isso não sei que livros ficam de fora e não envio nada. "
                       "Corrige o ficheiro: se o apagares, os livros que as categorias deixavam de fora podem ser enviados."),
    "err.foreign_host": ("address outside Google: {host}", "endereço fora do Google: {host}"),
    "err.redirects": ("too many redirects", "demasiados redireccionamentos"),
    "err.refresh_refused": ("Google refused to renew access ({code})", "o Google recusou renovar o acesso ({code})"),
    "err.http": ("Google answered {code} ({host})", "o Google respondeu {code} ({host})"),
    "err.offline": ("no connection to Google after several attempts", "sem ligação ao Google depois de várias tentativas"),
    "err.auth_refused": ("Google refused the authorization ({code})", "o Google recusou a autorização ({code})"),
    "err.no_refresh": ("Google did not return a refresh token; run 'authorize' again",
                       "o Google não devolveu um token de renovação; corre 'autorizar' outra vez"),
    "err.copy_mismatch": ("the copy of '{title}' on the Kobo differs from the original",
                          "a cópia de '{title}' para o Kobo saiu diferente do original"),
    "err.not_book": ("the file received is neither EPUB nor PDF", "o ficheiro recebido não é EPUB nem PDF"),
    "err.no_link": ("no download link", "sem link de download"),
    "err.prefix": ("Error: {msg}", "Erro: {msg}"),
    "auth.opening": ("Opening the browser so you can allow access to your Play Books library.",
                     "A abrir o browser para autorizares o acesso à tua biblioteca do Play Books."),
    "auth.copy_url": ("If the browser does not open, copy this address into it:",
                      "Se o browser não abrir, copia este endereço para lá:"),
    "auth.saved": ("Authorization saved. Now run: python playbooks_kobo.py plan",
                   "Autorização guardada. Agora corre: python playbooks_kobo.py plano"),
    "auth.page_title": ("Done.", "Pronto."),
    "auth.page_body": ("You can close this window and go back to the program.",
                       "Já podes fechar esta janela e voltar ao programa."),
    "app.title": ("Play Books to Kobo", "Play Books para o Kobo"),
    "renew.text": ("Google removed this program's access, as it does every 7 days while the app is in testing mode.\n\n"
                   "Press OK to open the browser and renew access.",
                   "O Google retirou o acesso deste programa, como faz de 7 em 7 dias enquanto a app está em modo de teste.\n\n"
                   "Carrega em OK para abrir o browser e renovar o acesso."),
    "plan.snapshot": ("The Kobo is not connected: comparing with the last saved list.",
                      "O Kobo não está ligado: comparo com a última lista guardada."),
    "plan.no_kobo": ("The Kobo is not connected and there is no saved list: plug it in so the comparison makes sense.",
                     "O Kobo não está ligado e não há lista guardada: liga-o ao PC para a comparação fazer sentido."),
    "plan.totals": ("Play Books: {books} books. Kobo: {kobo} books.", "Play Books: {books} livros. Kobo: {kobo} livros."),
    "plan.partial": ("Only part of the title matches ({n}); check they are the same book:",
                     "Iguais só em parte do título ({n}), confirma se são o mesmo livro:"),
    "plan.file": ("Full list: {path}", "Lista completa: {path}"),
    "sync.totals": ("Play Books: {books} books, {new} new since last time.",
                    "Play Books: {books} livros, {new} novos desde a última vez."),
    "sync.downloaded": ("Downloaded now: {done}. Failed: {failed}.", "Descarregados agora: {done}. Falharam: {failed}."),
    "sync.copied": ("Copied to the Kobo ({folder}): {n}.", "Copiados para o Kobo ({folder}): {n}."),
    "sync.skipped": (" Already there: {n}.", " Já lá estavam: {n}."),
    "sync.eject": ("Eject the Kobo so it imports the new books.", "Ejecta o Kobo para ele importar os livros novos."),
    "sync.waiting": ("The Kobo is not connected: {n} books wait in {path}.",
                     "O Kobo não está ligado: {n} livros ficam à espera em {path}."),
    "progress.download": ("Downloading {i} of {n}: {title}", "A descarregar {i} de {n}: {title}"),
    "progress.copy": ("Copying to the Kobo {i} of {n}: {title}", "A copiar para o Kobo {i} de {n}: {title}"),
    "cli.kobo": ("Kobo connected at {root} with {n} books.", "Kobo ligado em {root} com {n} livros."),
    "cli.no_kobo": ("The Kobo is not connected.", "O Kobo não está ligado."),
    "cli.never": ("No sync yet.", "Ainda não houve nenhuma sincronização."),
    "cli.last": ("Last sync: {when}.", "Última sincronização: {when}."),
    "cli.failed_item": ("  failed: {title} ({error})", "  falhou: {title} ({error})"),
    "help.description": ("Copies new books from Google Play Books to a Kobo.",
                         "Leva os livros novos do Google Play Books para o Kobo."),
    "help.authorize": ("connect the program to your Google account (once)", "liga o programa à tua conta Google (uma vez)"),
    "help.plan": ("compare Play Books with the Kobo, copying nothing", "compara o Play Books com o Kobo, sem copiar nada"),
    "help.sync": ("download the new books and copy them to the Kobo", "descarrega os livros novos e copia-os para o Kobo"),
    "help.start": ("first run only", "só na primeira vez"),
    "help.scheduled": ("for scheduled runs: asks Google less often and renews access in a dialog",
                       "para corridas agendadas: vai menos vezes ao Google e pede a renovação numa janela"),
    "help.status": ("show what has been done", "mostra o que já foi feito"),
    "app.kobo_on": ("Kobo connected ({root})", "Kobo ligado ({root})"),
    "app.kobo_off": ("The Kobo is not connected", "O Kobo não está ligado"),
    "app.last": ("Last time: {when}", "Última vez: {when}"),
    "app.waiting": ("{n} books waiting for the Kobo", "{n} livros à espera do Kobo"),
    "app.send": ("Send new books", "Enviar livros novos"),
    "app.sending": ("Sending...", "A enviar..."),
    "app.exclusions": ("Books not to send", "Livros a não enviar"),
    "app.done": ("Done.", "Pronto."),
    "app.unexpected": ("Unexpected error: {err}", "Erro inesperado: {err}"),
    "exclude.header": ("# Books this program never sends to the Kobo.\n"
                       "# One per line: the Google volume id, then # and a note for yourself.\n",
                       "# Livros que o programa nunca envia para o Kobo.\n"
                       "# Um por linha: o identificador do Google e, depois do #, uma nota para ti.\n"),
}


class UserActionNeeded(Exception):
    """Something only the user can fix (credential, Kobo not plugged in)."""


class AuthExpired(UserActionNeeded):
    """Google refused the refresh token (Testing apps lose it after 7 days)."""


class SyncError(Exception):
    """A run failed; the message is shown to the user."""


def home() -> Path:
    return Path(os.environ.get("PLAYBOOKS_KOBO_HOME") or Path.home() / ".playbooks-kobo")


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- settings and language

def system_locale() -> str:
    """Like 'pt-PT' or 'en-US'; empty when unknown."""
    if os.name == "nt":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(85)
            if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, 85):
                return buf.value
        except (AttributeError, OSError):
            pass
    import locale
    name = locale.getlocale()[0] or os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
    return name.split(".")[0].replace("_", "-")


def settings() -> dict:
    """language and country: environment variable, then config.json, then the system locale."""
    config: dict = {}
    path = home() / "config.json"
    if path.is_file():
        try:
            config = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            config = {}
    loc = system_locale()
    language = (os.environ.get("PLAYBOOKS_KOBO_LANG") or config.get("language")
                or ("pt" if loc.lower().startswith("pt") else "en"))
    region = loc.split("-")[-1] if "-" in loc else ""
    country = os.environ.get("PLAYBOOKS_KOBO_COUNTRY") or config.get("country") or (region if len(region) == 2 else "US")
    return {"language": "pt" if language.lower().startswith("pt") else "en", "country": country.upper()}


def t(key: str, **values) -> str:
    english, portuguese = MESSAGES[key]
    text = portuguese if settings()["language"] == "pt" else english
    return text.format(**values) if values else text


# ---------------------------------------------------------------- output

LISTENERS: list = []
PROGRESS: list = []


def report(phase: str, number: int, total: int, title: str) -> None:
    """Per-book progress: structured for the window, a sentence for the log."""
    for callback in PROGRESS:
        callback(phase, number, total, title)
    say(t(f"progress.{phase}", i=number, n=total, title=title))


def migrate_legacy_names(base: Path) -> None:
    """Rename data files from the first (Portuguese-only) version; never overwrites."""
    for old, new in LEGACY_NAMES.items():
        if (base / old).exists() and not (base / new).exists():
            os.replace(base / old, base / new)


def log(msg: str) -> None:
    h = home()
    h.mkdir(parents=True, exist_ok=True)
    path = h / LOG_FILE
    with path.open("a", encoding="utf-8") as f:
        f.write(f"{now()} {msg}\n")
    if path.stat().st_size > 1_000_000:
        lines = path.read_text(encoding="utf-8").splitlines()[-2000:]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def say(msg: str) -> None:
    if sys.stdout is not None:
        try:
            print(msg, flush=True)
        except (OSError, ValueError):
            pass
    for listener in LISTENERS:
        listener(msg)
    log(msg)


# ---------------------------------------------------------------- matching

def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^0-9a-z]+", " ", text.lower())
    return " ".join(text.split())


def title_norm(title: str) -> str:
    return norm(re.sub(r"\.(pdf|epub|kepub|mobi|azw3?)\s*$", "", title or "", flags=re.IGNORECASE))


def author_tokens(authors) -> set[str]:
    if isinstance(authors, str):
        authors = [authors]
    tokens: set[str] = set()
    for name in authors or []:
        tokens |= {t for t in norm(name).split() if len(t) >= 3 and t not in STOPWORDS}
    return tokens


def same_book(title1, authors1, title2, authors2) -> str | None:
    """'exact', 'partial' or None. Authors must overlap when both sides have them."""
    n1, n2 = title_norm(title1), title_norm(title2)
    if not n1 or not n2:
        return None
    a1, a2 = author_tokens(authors1), author_tokens(authors2)
    both_known = bool(a1) and bool(a2)
    if both_known and not (a1 & a2):
        return None
    if n1 == n2:
        return "exact"
    if not both_known:
        return None
    short, longer = sorted((n1, n2), key=len)
    found = re.search(r"(^| )" + re.escape(short) + r"( |$)", longer)
    if len(short) < 6 or not found:
        return None
    extra = (longer[:found.start()] + " " + longer[found.end():]).split()
    if all(token.isdigit() for token in extra):
        return None
    series = any(any(c.isdigit() for c in t) for t in extra) and any(len(t) >= 3 and t.isalpha() for t in extra)
    if len(short.split()) >= 3 or series:
        return "partial"
    return None


def find_match(rec: dict, books: list[dict]) -> tuple[dict | None, str | None]:
    partial = None
    for book in books:
        kind = same_book(rec["title"], rec["authors"], book["title"], book["authors"])
        if kind == "exact":
            return book, kind
        if kind == "partial" and partial is None:
            partial = book
    return (partial, "partial") if partial else (None, None)


# ---------------------------------------------------------------- Google

def parse_item(item: dict) -> dict:
    info = item.get("volumeInfo") or {}
    access = item.get("accessInfo") or {}
    links, acs = [], False
    for kind in ("epub", "pdf"):
        block = access.get(kind) or {}
        if block.get("downloadLink"):
            links.append(block["downloadLink"])
        if block.get("acsTokenLink"):
            acs = True
    uploaded = [link for link in links if "output=uploaded_content" in link]
    drm = acs and not uploaded
    link = None if drm else (uploaded or links or [None])[0]
    return {
        "id": item["id"],
        "title": info.get("title") or "",
        "authors": info.get("authors") or [],
        "link": link,
        "drm": drm,
    }


def host_allowed(url: str) -> bool:
    parts = urllib.parse.urlparse(url)
    if parts.scheme != "https":
        return False
    host = (parts.hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in ALLOWED_DOMAINS)


def https(url: str) -> str:
    return "https://" + url[len("http://"):] if url.startswith("http://") else url


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def http_get(url: str, token: str, max_hops: int = 5) -> bytes:
    """GET with the bearer token, following redirects only inside Google domains."""
    for _ in range(max_hops):
        if not host_allowed(url):
            raise SyncError(t("err.foreign_host", host=urllib.parse.urlparse(url).hostname))
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "User-Agent": USER_AGENT})
        try:
            with _OPENER.open(req, timeout=120) as resp:
                return resp.read()
        except urllib.error.HTTPError as err:
            if err.code in (301, 302, 303, 307, 308) and err.headers.get("Location"):
                url = https(urllib.parse.urljoin(url, err.headers["Location"]))
                err.close()
                continue
            raise
    raise SyncError(t("err.redirects"))


def load_client(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    client = data.get("installed") or data.get("web")
    if not client or "client_id" not in client:
        raise UserActionNeeded(t("err.bad_secret", path=path))
    client.setdefault("token_uri", "https://oauth2.googleapis.com/token")
    client.setdefault("auth_uri", "https://accounts.google.com/o/oauth2/auth")
    return client


class GoogleSession:
    def __init__(self, base: Path):
        secret_path = base / "client_secret.json"
        token_path = base / "token.json"
        if not secret_path.is_file():
            raise UserActionNeeded(t("err.no_secret", path=secret_path))
        if not token_path.is_file():
            raise UserActionNeeded(t("err.not_authorized"))
        self.client = load_client(secret_path)
        self.refresh_token = json.loads(token_path.read_text(encoding="utf-8"))["refresh_token"]
        self._access: str | None = None

    def token(self, force: bool = False) -> str:
        if self._access and not force:
            return self._access
        body = urllib.parse.urlencode({
            "client_id": self.client["client_id"],
            "client_secret": self.client["client_secret"],
            "refresh_token": self.refresh_token,
            "grant_type": "refresh_token",
        }).encode()
        req = urllib.request.Request(self.client["token_uri"], data=body, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                self._access = json.loads(resp.read())["access_token"]
        except urllib.error.HTTPError as err:
            if err.code in (400, 401):
                raise AuthExpired(t("err.auth_expired")) from err
            raise SyncError(t("err.refresh_refused", code=err.code)) from err
        return self._access

    def get(self, url: str) -> bytes:
        waits = [2, 5, 15, 30]
        for attempt, wait in enumerate(waits):
            try:
                return http_get(url, self.token())
            except urllib.error.HTTPError as err:
                if err.code == 401 and attempt == 0:
                    self.token(force=True)
                    continue
                if err.code in (429, 500, 502, 503, 504):
                    time.sleep(wait)
                    continue
                raise SyncError(t("err.http", code=err.code, host=urllib.parse.urlparse(url).hostname)) from err
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                time.sleep(wait)
        raise SyncError(t("err.offline"))


def ask_to_renew() -> bool:
    """Windows dialog shown by a scheduled run when Google asks for consent again."""
    if os.name != "nt":
        return False
    import ctypes
    flags = 0x1 | 0x40 | 0x10000 | 0x40000
    return ctypes.windll.user32.MessageBoxW(None, t("renew.text"), t("app.title"), flags) == 1


def fetch_library(session: GoogleSession) -> list[dict]:
    items: list[dict] = []
    start = 0
    country = settings()["country"]
    while True:
        query = urllib.parse.urlencode({
            "country": country,
            "maxResults": PAGE,
            "startIndex": start,
            "fields": "totalItems,items(id,volumeInfo(title,authors),accessInfo(epub,pdf))",
        })
        data = json.loads(session.get(f"{SHELF_URL}?{query}"))
        page = data.get("items") or []
        items += [parse_item(i) for i in page]
        start += len(page)
        if not page or start >= int(data.get("totalItems") or 0) or start >= 20000:
            return items


def authorize(base: Path) -> int:
    secret_path = base / "client_secret.json"
    if not secret_path.is_file():
        raise UserActionNeeded(t("err.no_secret", path=secret_path))
    client = load_client(secret_path)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    result: dict = {}
    page = (f"<html><head><meta charset='utf-8'></head><body style='font-family:sans-serif;margin:3em'>"
            f"<h2>{t('auth.page_title')}</h2><p>{t('auth.page_body')}</p></body></html>").encode("utf-8")

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if query.get("state", [None])[0] != state:
                self.send_response(404)
                self.end_headers()
                return
            result["code"] = query.get("code", [None])[0]
            result["error"] = query.get("error", [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(page)))
            self.end_headers()
            self.wfile.write(page)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 5
    redirect_uri = f"http://127.0.0.1:{server.server_address[1]}"
    url = client["auth_uri"] + "?" + urllib.parse.urlencode({
        "client_id": client["client_id"],
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    })
    say(t("auth.opening"))
    say(t("auth.copy_url"))
    say(url)
    webbrowser.open(url)
    deadline = time.time() + 600
    try:
        while "code" not in result and time.time() < deadline:
            server.handle_request()
    finally:
        server.server_close()
    if not result.get("code"):
        raise UserActionNeeded(t("err.auth_incomplete", reason=result.get("error") or t("reason.timeout")))
    body = urllib.parse.urlencode({
        "code": result["code"],
        "client_id": client["client_id"],
        "client_secret": client["client_secret"],
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
        "code_verifier": verifier,
    }).encode()
    req = urllib.request.Request(client["token_uri"], data=body, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            tokens = json.loads(resp.read())
    except urllib.error.HTTPError as err:
        raise SyncError(t("err.auth_refused", code=err.code)) from err
    if not tokens.get("refresh_token"):
        raise SyncError(t("err.no_refresh"))
    write_json(base / "token.json", {"refresh_token": tokens["refresh_token"], "created": now()})
    say(t("auth.saved"))
    return 0


# ---------------------------------------------------------------- files

def book_kind(data: bytes) -> str | None:
    if data[:5] == b"%PDF-":
        return "pdf"
    if data[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                if archive.read("mimetype").strip() == b"application/epub+zip":
                    return "epub"
        except (zipfile.BadZipFile, KeyError):
            return None
    return None


def file_name(title: str, authors: list[str], ext: str, fallback: str) -> str:
    author = (authors[0] if authors else "").strip()
    base = f"{author} - {title}" if author and title else (title or author)
    base = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", base)
    base = " ".join(base.split()).strip(" .")[:110].strip(" .")
    return f"{base or fallback}.{ext}"


def unique_path(folder: Path, name: str) -> Path:
    path = folder / name
    stem, suffix, n = path.stem, path.suffix, 2
    while path.exists():
        path = folder / f"{stem} ({n}){suffix}"
        n += 1
    return path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


# ---------------------------------------------------------------- Kobo

def kobo_candidates() -> list[Path]:
    """Mount points where a Kobo may appear: drive letters on Windows, volume folders elsewhere."""
    if os.name == "nt":
        return [Path(f"{letter}:\\") for letter in string.ascii_uppercase[2:]]
    user = os.environ.get("USER", "")
    found: list[Path] = []
    for parent in (Path("/Volumes"), Path("/media") / user, Path("/run/media") / user, Path("/media"), Path("/mnt")):
        try:
            found += [p for p in parent.iterdir() if p.is_dir()]
        except OSError:
            continue
    return found


def find_kobo() -> Path | None:
    for root in kobo_candidates():
        try:
            if (root / ".kobo" / "KoboReader.sqlite").is_file():
                return root
        except OSError:
            continue
    return None


def read_kobo_books(root: Path) -> list[dict]:
    """Books in the Kobo library (sideloaded and store), read from a copy of its database."""
    source = root / ".kobo" / "KoboReader.sqlite"
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "KoboReader.sqlite"
        shutil.copyfile(source, copy)
        wal = source.with_name(source.name + "-wal")
        if wal.is_file():
            shutil.copyfile(wal, copy.with_name(copy.name + "-wal"))
        con = sqlite3.connect(str(copy))
        try:
            rows = con.execute("SELECT Title, Attribution FROM content WHERE ContentType = 6").fetchall()
        finally:
            con.close()
    return [{"title": title or "", "authors": [author] if author else []} for title, author in rows]


# ---------------------------------------------------------------- sync logic

def new_state() -> dict:
    return {"created": now(), "volumes": {}, "kobo_snapshot": [], "kobo_snapshot_at": None, "last_sync": None}


def load_exclusions(base: Path) -> set[str]:
    """Volume ids in exclude.txt: one per line, anything after # is a note."""
    path = base / EXCLUDE_FILE
    if not path.is_file():
        return set()
    ids = set()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        token = line.split("#", 1)[0].strip()
        if token:
            ids.add(token.split()[0])
    return ids


def load_categories(base: Path) -> list[dict]:
    """The user's own categories: [{"id", "name", "send", "books": [volume ids]}].
    A file that cannot be read stops everything: reading it as empty would send the books it holds back."""
    path = base / CATEGORIES_FILE
    if not path.is_file():
        return []
    try:
        listed = json.loads(path.read_text(encoding="utf-8"))["categories"]
        if not isinstance(listed, list) or not all(map(valid_category, listed)):
            raise TypeError("categories")
    except (ValueError, KeyError, TypeError):
        raise UserActionNeeded(t("err.categories", path=path)) from None
    return listed


def valid_category(c: object) -> bool:
    """Every field as save_categories writes it; anything else could silently stop holding books back."""
    return (isinstance(c, dict)
            and isinstance(c.get("id"), str) and bool(c["id"])
            and isinstance(c.get("name"), str) and bool(c["name"].strip())
            and isinstance(c.get("send"), bool)
            and isinstance(c.get("books"), list) and all(isinstance(v, str) for v in c["books"]))


def save_categories(base: Path, categories: list[dict]) -> None:
    write_json(base / CATEGORIES_FILE, {"categories": categories})


def blocked_ids(base: Path) -> set[str]:
    """Books never to send: listed in exclude.txt, or in a category whose Kobo switch is off."""
    blocked = load_exclusions(base)
    for category in load_categories(base):
        if not category.get("send", True):
            blocked |= set(category.get("books", []))
    return blocked


def refresh_blocked(base: Path, state: dict) -> None:
    """Apply exclusions and category switches to books that are not on the Kobo yet."""
    blocked = blocked_ids(base)
    for rec in state["volumes"].values():
        if rec["id"] in blocked and rec["status"] in ("to_download", "pending", "failed", "known"):
            if rec.get("file"):
                (base / OUTBOX_DIR / rec.pop("file")).unlink(missing_ok=True)
            rec["status"] = "excluded"
            rec.pop("forced", None)
        elif rec["id"] not in blocked and rec["status"] == "excluded":
            rec.update(status="to_download", attempts=0)
            rec.pop("error", None)


def set_excluded(base: Path, rec: dict, excluded: bool) -> None:
    """Add or remove one book in exclude.txt, keeping every other line as it is."""
    path = base / EXCLUDE_FILE
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.is_file() else t("exclude.header").splitlines()
    kept = [line for line in lines if line.split("#", 1)[0].split()[:1] != [rec["id"]]]
    if excluded:
        note = " - ".join(part for part in (rec.get("title", ""), ", ".join(rec.get("authors", []))) if part)
        kept.append(f"{rec['id']}  # {' '.join(note.split())}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")


def apply_book_action(base: Path, state: dict, vid: str, action: str) -> dict:
    """'exclude': never send this book. 'send': queue it for the next sync, even if it looks like it is on the Kobo."""
    rec = state["volumes"][vid]
    if action == "exclude":
        set_excluded(base, rec, True)
        if rec["status"] in ("to_download", "pending", "failed", "known"):
            if rec.get("file"):
                (base / OUTBOX_DIR / rec.pop("file")).unlink(missing_ok=True)
            rec["status"] = "excluded"
        rec.pop("forced", None)
    elif action == "send":
        if rec["status"] == "drm" or not rec.get("link"):
            raise ValueError(vid)
        set_excluded(base, rec, False)
        if rec["status"] != "pending":
            forced = rec["status"] in ("on_kobo", "delivered", "duplicate")
            rec.update(status="to_download", attempts=0, forced=forced)
            rec.pop("error", None)
    else:
        raise ValueError(action)
    return rec


def classify(library: list[dict], state: dict, kobo_books: list[dict], start_mode: str | None = None,
             excluded: set[str] | frozenset = frozenset()) -> dict:
    """Give every volume not seen before a status. Returns counts of new statuses."""
    volumes = state["volumes"]
    counts: dict[str, int] = {}
    for vid in excluded:
        rec = volumes.get(vid)
        if rec and rec["status"] in ("to_download", "failed", "pending"):
            rec["status"] = "excluded"
    for item in library:
        if item["id"] in excluded and item["id"] not in volumes:
            volumes[item["id"]] = {"id": item["id"], "title": item["title"], "authors": item["authors"],
                                   "link": item["link"], "added": now(), "status": "excluded"}
            counts["excluded"] = counts.get("excluded", 0) + 1
    kept = [v for v in volumes.values() if v["status"] != "duplicate"]
    for item in library:
        if item["id"] in volumes:
            continue
        rec = {"id": item["id"], "title": item["title"], "authors": item["authors"], "link": item["link"], "added": now()}
        twin, _ = find_match(rec, kept)
        if twin is not None:
            rec["status"], rec["twin"] = "duplicate", twin["id"]
        elif item["drm"]:
            rec["status"] = "drm"
        elif start_mode == "new":
            rec["status"] = "known"
        else:
            on_kobo, how = find_match(rec, kobo_books)
            if on_kobo is not None:
                rec["status"], rec["kobo_title"], rec["match"] = "on_kobo", on_kobo["title"], how
            elif rec["link"]:
                rec["status"], rec["attempts"] = "to_download", 0
            else:
                rec["status"], rec["error"] = "failed", t("err.no_link")
        volumes[item["id"]] = rec
        if rec["status"] != "duplicate":
            kept.append(rec)
        counts[rec["status"]] = counts.get(rec["status"], 0) + 1
    return counts


def download_new(state: dict, session: GoogleSession, outbox: Path) -> tuple[int, int]:
    outbox.mkdir(parents=True, exist_ok=True)
    done = failed = 0
    targets = [r for r in state["volumes"].values()
               if r["status"] == "to_download"
               or (r["status"] == "failed" and r.get("link") and r.get("attempts", 0) < MAX_ATTEMPTS)]
    for number, rec in enumerate(targets, 1):
        report("download", number, len(targets), rec["title"])
        rec["attempts"] = rec.get("attempts", 0) + 1
        try:
            data = session.get(https(rec["link"]))
        except SyncError as err:
            rec["status"], rec["error"] = "failed", str(err)
            failed += 1
            continue
        kind = book_kind(data)
        if kind is None:
            rec["status"], rec["error"] = "failed", t("err.not_book")
            failed += 1
            continue
        path = unique_path(outbox, file_name(rec["title"], rec["authors"], kind, rec["id"]))
        path.write_bytes(data)
        rec.update(status="pending", file=path.name, size=len(data), sha256=hashlib.sha256(data).hexdigest())
        rec.pop("error", None)
        done += 1
        time.sleep(0.3)
    return done, failed


def deliver(state: dict, kobo_root: Path, kobo_books: list[dict], outbox: Path) -> tuple[int, int]:
    """Copy pending books to the Kobo. Returns (copied, skipped because already on the Kobo).
    First removes any .part file that a copy cut short (program closed, cable pulled) left on the Kobo."""
    for leftover in (kobo_root / KOBO_FOLDER).glob("*.part"):
        leftover.unlink(missing_ok=True)
    pending = [r for r in state["volumes"].values() if r["status"] == "pending"]
    skipped = 0
    for rec in list(pending):
        on_kobo, how = (None, None) if rec.get("forced") else find_match(rec, kobo_books)
        if on_kobo is not None:
            rec.update(status="on_kobo", kobo_title=on_kobo["title"], match=how)
            (outbox / rec["file"]).unlink(missing_ok=True)
            pending.remove(rec)
            skipped += 1
    for rec in list(pending):
        if not (outbox / rec["file"]).is_file():
            rec.update(status="to_download", attempts=0)
            pending.remove(rec)
    if not pending:
        return 0, skipped
    need = sum((outbox / r["file"]).stat().st_size for r in pending)
    free = shutil.disk_usage(kobo_root).free
    if need + SPACE_MARGIN > free:
        raise UserActionNeeded(t("err.space", need=need // 2**20, free=free // 2**20))
    folder = kobo_root / KOBO_FOLDER
    folder.mkdir(exist_ok=True)
    copied = 0
    for number, rec in enumerate(pending, 1):
        report("copy", number, len(pending), rec["title"])
        source = outbox / rec["file"]
        target = folder / rec["file"]
        if not (target.exists() and sha256(target) == rec["sha256"]):
            target = unique_path(folder, rec["file"])
            part = target.with_name(target.name + ".part")
            shutil.copyfile(source, part)
            if sha256(part) != rec["sha256"]:
                part.unlink(missing_ok=True)
                raise SyncError(t("err.copy_mismatch", title=rec["title"]))
            os.replace(part, target)
        source.unlink()
        rec.pop("forced", None)
        rec.update(status="delivered", kobo_path=str(target.relative_to(kobo_root)), delivered=now())
        copied += 1
    return copied, skipped


# ---------------------------------------------------------------- commands

class Lock:
    def __init__(self, base: Path):
        self.path = base / "lock"

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if time.time() - self.path.stat().st_mtime < LOCK_STALE_SECONDS:
                raise UserActionNeeded(t("err.running"))
            self.path.unlink(missing_ok=True)
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        return self

    def __exit__(self, *exc):
        self.path.unlink(missing_ok=True)


def fetch_due(state: dict, kobo_connected: bool, now_ts: float | None = None) -> bool:
    """Scheduled runs ask Google every 6 h, or every 15 min while the Kobo is plugged in."""
    last = state.get("last_fetch")
    if not last:
        return True
    age = (time.time() if now_ts is None else now_ts) - dt.datetime.fromisoformat(last).timestamp()
    return age >= (FETCH_EVERY_WITH_KOBO if kobo_connected else FETCH_EVERY)


def load_state(base: Path) -> dict | None:
    path = base / STATE_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def kobo_reference(state: dict | None) -> tuple[Path | None, list[dict] | None]:
    root = find_kobo()
    if root is None:
        return None, None
    books = read_kobo_books(root)
    if state is not None:
        state["kobo_snapshot"] = books
        state["kobo_snapshot_at"] = now()
    return root, books


def cmd_plan(args) -> int:
    base = home()
    session = GoogleSession(base)
    library = fetch_library(session)
    root, kobo_books = kobo_reference(None)
    if kobo_books is None:
        state = load_state(base)
        kobo_books = (state or {}).get("kobo_snapshot") or []
        say(t("plan.snapshot") if kobo_books else t("plan.no_kobo"))
    trial = new_state()
    counts = classify(library, trial, kobo_books, start_mode="all", excluded=blocked_ids(base))
    rows = sorted(trial["volumes"].values(), key=lambda r: (r["status"], norm(r["title"])))
    statuses = ("on_kobo", "excluded", "duplicate", "to_download", "drm", "failed")
    labels = {s: t(f"label.{s}") for s in statuses}
    with (base / PLAN_FILE).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(t("csv.header").split(";"))
        for r in rows:
            cells = [labels.get(r["status"], r["status"]), r["title"], ", ".join(r["authors"]),
                     r.get("kobo_title", ""), r.get("match", ""), r["id"]]
            writer.writerow([" ".join(c.split()) for c in cells])
    say(t("plan.totals", books=len(library), kobo=len(kobo_books)))
    for status in statuses:
        if counts.get(status):
            say(f"  {labels[status]}: {counts[status]}")
    partial = [r for r in rows if r.get("match") == "partial"]
    if partial:
        say(t("plan.partial", n=len(partial)))
        for r in partial[:15]:
            say(f"  Play Books: {r['title']}  |  Kobo: {r['kobo_title']}")
    say(t("plan.file", path=base / PLAN_FILE))
    return 0


def cmd_sync(args) -> int:
    base = home()
    state = load_state(base)
    first = state is None
    if first and not args.start:
        raise UserActionNeeded(t("err.first_run"))
    if not first and args.start:
        raise UserActionNeeded(t("err.start_once"))
    blocked = blocked_ids(base)
    state = state or new_state()
    root, kobo_books = kobo_reference(state)
    if first and args.start == "all" and root is None:
        raise UserActionNeeded(t("err.all_needs_kobo"))
    outbox = base / OUTBOX_DIR
    library, counts, downloaded, failed = None, {}, 0, 0
    if first or not args.scheduled or fetch_due(state, root is not None):
        session = GoogleSession(base)
        try:
            library = fetch_library(session)
        except AuthExpired:
            renew = getattr(args, "renew", None) or (ask_to_renew if args.scheduled else None)
            if not (renew and renew()):
                raise
            authorize(base)
            session = GoogleSession(base)
            library = fetch_library(session)
        counts = classify(library, state, kobo_books if kobo_books is not None else state["kobo_snapshot"],
                          start_mode=args.start if first else None, excluded=blocked)
        for rec in state["volumes"].values():
            if rec["status"] == "excluded" and rec.get("file"):
                (outbox / rec.pop("file")).unlink(missing_ok=True)
        downloaded, failed = download_new(state, session, outbox)
        state["last_fetch"] = now()
    copied = skipped = 0
    try:
        if root is not None:
            copied, skipped = deliver(state, root, kobo_books, outbox)
    finally:
        state["last_sync"] = now()
        write_json(base / STATE_FILE, state)
    waiting = sum(1 for r in state["volumes"].values() if r["status"] == "pending")
    if library is None and not copied and not skipped:
        return 0
    if library is not None:
        say(t("sync.totals", books=len(library), new=sum(counts.values())))
    for status, n in sorted(counts.items()):
        say(f"  {t('status.' + status)}: {n}")
    if downloaded or failed:
        say(t("sync.downloaded", done=downloaded, failed=failed))
    if root is not None:
        say(t("sync.copied", folder=root / KOBO_FOLDER, n=copied) + (t("sync.skipped", n=skipped) if skipped else ""))
        if copied:
            say(t("sync.eject"))
    elif waiting:
        say(t("sync.waiting", n=waiting, path=outbox))
    return 0


def cmd_status(args) -> int:
    base = home()
    state = load_state(base)
    root = find_kobo()
    say(t("cli.kobo", root=root, n=len(read_kobo_books(root))) if root else t("cli.no_kobo"))
    if state is None:
        say(t("cli.never"))
        return 0
    say(t("cli.last", when=state.get("last_sync") or "-"))
    totals: dict[str, int] = {}
    for rec in state["volumes"].values():
        totals[rec["status"]] = totals.get(rec["status"], 0) + 1
    for status, n in sorted(totals.items(), key=lambda kv: -kv[1]):
        say(f"  {t('status.' + status)}: {n}")
    for rec in state["volumes"].values():
        if rec["status"] == "failed":
            say(t("cli.failed_item", title=rec["title"], error=rec.get("error", "")))
    return 0


COMMANDS = {"autorizar": "authorize", "plano": "plan", "sincronizar": "sync", "estado": "status"}
START_MODES = {"novos": "new", "todos": "all"}


def main(argv=None) -> int:
    if sys.stdout is not None and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="playbooks_kobo", description=t("help.description"))
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("authorize", aliases=["autorizar"], help=t("help.authorize"))
    sub.add_parser("plan", aliases=["plano"], help=t("help.plan"))
    sync = sub.add_parser("sync", aliases=["sincronizar"], help=t("help.sync"))
    sync.add_argument("--start", "--inicio", dest="start", choices=["new", "all", "novos", "todos"], help=t("help.start"))
    sync.add_argument("--scheduled", "--agendado", dest="scheduled", action="store_true", help=t("help.scheduled"))
    sub.add_parser("status", aliases=["estado"], help=t("help.status"))
    return run(parser.parse_args(argv))


def run(args) -> int:
    """Run one command; the window calls this with args.renew set to its own dialog."""
    migrate_legacy_names(home())
    args.cmd = COMMANDS.get(args.cmd, args.cmd)
    if getattr(args, "start", None):
        args.start = START_MODES.get(args.start, args.start)
    for name, default in (("start", None), ("scheduled", False)):
        if not hasattr(args, name):
            setattr(args, name, default)
    try:
        if args.cmd == "authorize":
            return authorize(home())
        if args.cmd == "status":
            return cmd_status(args)
        with Lock(home()):
            return cmd_plan(args) if args.cmd == "plan" else cmd_sync(args)
    except UserActionNeeded as err:
        say(str(err))
        return 2
    except SyncError as err:
        say(t("err.prefix", msg=err))
        return 1


if __name__ == "__main__":
    sys.exit(main())
