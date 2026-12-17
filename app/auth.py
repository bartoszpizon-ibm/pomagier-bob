"""
Uproszczone logowanie bez bazy danych.

Konfiguracja — zmienne środowiskowe albo st.secrets (Streamlit Community Cloud: Settings → Secrets):
  ACE_USERS='{"jan.kowalski@pl.ibm.com": "pbkdf2$...", ...}'   login -> hash hasła
                        samo ustawienie ACE_USERS włącza logowanie (fail-safe)
  ACE_REQUIRE_LOGIN=1   wymusza logowanie także gdy lista użytkowników jest pusta (wtedy: błąd konfiguracji)
  Bez żadnej z tych wartości aplikacja działa bez logowania (lokalnie).

Generowanie wpisu dla użytkownika (wypisuje linijkę TOML do sekcji [ACE_USERS] w Secrets):
  python -m app.auth jan.kowalski@pl.ibm.com

Opcjonalnie:
  ACE_SECRET            klucz do podpisu ciasteczka sesji (domyślnie pochodna ACE_USERS)
  ACE_SESSION_HOURS     ważność sesji w godzinach (domyślnie 12)

Linki w aplikacji (?pl=, ?reset=) przeładowują stronę = nowa sesja Streamlita, dlatego po
zalogowaniu ustawiane jest podpisane ciasteczko, z którego sesja jest odtwarzana.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time

_ITERATIONS = 240_000
_MAX_FAILS = 5          # po tylu błędach w sesji — blokada
_LOCK_SECONDS = 60


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), _ITERATIONS)
    return f"pbkdf2${_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, expected = stored.split("$")
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iters))
        return hmac.compare_digest(dk.hex(), expected)
    except (ValueError, TypeError):
        return False


def _conf(name: str, default: str = "") -> str:
    """Wartość z env, a jeśli jej brak — z st.secrets (Streamlit Community Cloud)."""
    val = os.environ.get(name)
    if val is None:
        try:
            import streamlit as st
            val = st.secrets.get(name)
        except Exception:
            val = None
    if val is None:
        return default
    return val if isinstance(val, str) else json.dumps(dict(val))


def _load_users() -> dict[str, str]:
    raw = _conf("ACE_USERS").strip()
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return {str(k).strip().lower(): str(v) for k, v in data.items()}
    except (ValueError, AttributeError):
        return {}


def login_required() -> bool:
    return (_conf("ACE_REQUIRE_LOGIN").strip().lower() in ("1", "true", "yes")
            or bool(_load_users()))


_COOKIE = "ace_auth"


def _secret() -> bytes:
    explicit = _conf("ACE_SECRET")
    if explicit:
        return explicit.encode()
    return hashlib.sha256(b"ace|" + _conf("ACE_USERS").encode()).digest()


def _b64(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


def _unb64(text: str) -> str:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4)).decode()


def _session_seconds() -> int:
    try:
        return int(float(_conf("ACE_SESSION_HOURS", "12")) * 3600)
    except ValueError:
        return 12 * 3600


def make_token(user: str, ttl: int | None = None) -> str:
    exp = int(time.time()) + (ttl if ttl is not None else _session_seconds())
    body = f"{_b64(user)}.{exp}"
    sig = hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{sig}"


def read_token(token: str | None) -> str | None:
    """Zwraca login z ważnego, poprawnie podpisanego tokenu, inaczej None."""
    try:
        b64user, exp, sig = (token or "").split(".")
        expected = hmac.new(_secret(), f"{b64user}.{exp}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected) or int(exp) < time.time():
            return None
        user = _unb64(b64user)
        return user if user in _load_users() else None
    except (ValueError, TypeError):
        return None


def _cookie_script(token: str | None) -> None:
    """Ustawia (token) albo kasuje (None) ciasteczko w oknie nadrzędnym."""
    import streamlit.components.v1 as components
    if token:
        age = _session_seconds()
        js = (f"const d=window.parent.document;"
              f"const sec=window.parent.location.protocol==='https:'?'; Secure':'';"
              f"d.cookie='{_COOKIE}={token}; Max-Age={age}; Path=/; SameSite=Lax'+sec;")
    else:
        js = f"window.parent.document.cookie='{_COOKIE}=; Max-Age=0; Path=/; SameSite=Lax';"
    components.html(f"<script>{js}</script>", height=0)


_LOGO_SVG = """
<svg class="ace-logo" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg" aria-label="IBM Ace of Sales">
  <defs>
    <mask id="ace-bars">
      <rect width="100" height="100" fill="#fff"/>
      <g fill="#000">
        <rect y="19" width="100" height="2.2"/><rect y="30" width="100" height="2.2"/>
        <rect y="41" width="100" height="2.2"/><rect y="52" width="100" height="2.2"/>
        <rect y="63" width="100" height="2.2"/><rect y="74" width="100" height="2.2"/>
        <rect y="85" width="100" height="2.2"/>
      </g>
    </mask>
  </defs>
  <rect width="100" height="100" rx="14" fill="#161616"/>
  <path mask="url(#ace-bars)" fill="#4589ff"
        d="M50 12C50 12 17 38 17 59C17 71 26 78 36 78C41 78 45 76 48 72C47 80 44 85 39 89L61 89C56 85 53 80 52 72C55 76 59 78 64 78C74 78 83 71 83 59C83 38 50 12 50 12Z"/>
</svg>
"""

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@300;400;600&display=swap');
html, body, [class*="css"], .stApp { font-family: 'IBM Plex Sans','Helvetica Neue',Arial,sans-serif !important; }
.stApp { background: #f4f4f4 !important; }
header, footer, #MainMenu, [data-testid="stHeader"], [data-testid="stToolbar"],
[data-testid="stSidebar"], [data-testid="collapsedControl"] { display: none !important; }
.stApp::before { content:""; position:fixed; top:0; left:0; right:0; height:4px; background:#0f62fe; z-index:9999; }
[data-testid="stMainBlockContainer"], .block-container { padding: 9vh 1rem 2rem !important; max-width: 460px !important; }
.ace-brand { text-align:center; margin-bottom: 28px; }
.ace-logo  { width: 84px; height: 84px; display:block; margin: 0 auto 18px; }
.ace-title { font-size: 32px; font-weight: 300; color:#161616; letter-spacing:-0.01em; margin:0; line-height:1.2; white-space:nowrap; }
.ace-title b { font-weight: 600; }
.ace-sub   { font-size: 14px; color:#525252; margin: 6px 0 0; }
[data-testid="stForm"] { background:#fff; border:1px solid #e0e0e0 !important; border-top:3px solid #0f62fe !important;
                          border-radius:0 !important; padding: 28px 28px 24px !important; box-shadow:0 2px 6px rgba(0,0,0,.08); }
[data-testid="stForm"] label p { font-size:12px !important; color:#525252 !important; letter-spacing:.32px; }
[data-testid="stForm"] input { background:#f4f4f4 !important; border-radius:0 !important; }
[data-testid="stForm"] [data-baseweb="input"], [data-testid="stForm"] [data-baseweb="base-input"] {
    background:#f4f4f4 !important; border-radius:0 !important; border:none !important; border-bottom:1px solid #8d8d8d !important; }
[data-testid="stForm"] [data-baseweb="input"]:focus-within { border-bottom:2px solid #0f62fe !important; }
[data-testid="stFormSubmitButton"] { width:100%; }
[data-testid="stFormSubmitButton"] button { width:100%; border-radius:0 !important; background:#0f62fe !important;
    border:none !important; color:#fff !important; height:48px; font-weight:400; }
[data-testid="stFormSubmitButton"] button:hover { background:#0353e9 !important; }
.ace-foot { text-align:center; font-size:12px; color:#8d8d8d; margin-top:18px; }
</style>
"""

_LOGOUT_CSS = """
<style>
.ibm-nav { padding-right: 190px !important; }
div.st-key-auth_logout { position: fixed !important; top: 10px; right: 24px; z-index: 10000; width:auto !important; }
div.st-key-auth_logout div[data-testid="stButton"] button { background:#262626 !important; border:1px solid #525252 !important;
    border-radius:0 !important; height:36px !important; min-height:36px !important; padding:0 14px !important; width:auto !important; }
div.st-key-auth_logout button p { color:#e0e0e0 !important; font-size:13px !important; font-weight:400 !important; }
div.st-key-auth_logout div[data-testid="stButton"] button:hover { background:#393939 !important; border-color:#8d8d8d !important; }
div.st-key-auth_logout button:hover p { color:#fff !important; }
</style>
"""


def require_login() -> None:
    """Wywołaj zaraz po st.set_page_config. Zatrzymuje renderowanie, dopóki użytkownik się nie zaloguje."""
    if not login_required():
        return

    import streamlit as st

    # Odtworzenie sesji z ciasteczka (po przeładowaniu strony, np. kliknięciu kafla produktu)
    if not st.session_state.get("auth_user") and not st.session_state.get("auth_logged_out"):
        cookie_user = read_token(st.context.cookies.get(_COOKIE))
        if cookie_user:
            st.session_state["auth_user"] = cookie_user

    if st.session_state.get("auth_user"):
        if st.session_state.pop("auth_set_cookie", False):
            _cookie_script(make_token(st.session_state["auth_user"]))
        st.markdown(_LOGOUT_CSS, unsafe_allow_html=True)
        with st.container(key="auth_logout"):
            if st.button(f"Sign out ({st.session_state['auth_user']})", key="auth_logout_btn"):
                st.session_state.clear()
                st.session_state["auth_logged_out"] = True
                st.rerun()
        return

    if st.session_state.get("auth_logged_out"):
        _cookie_script(None)

    st.markdown(_CSS, unsafe_allow_html=True)
    st.markdown(
        f'<div class="ace-brand">{_LOGO_SVG}'
        '<div class="ace-title">IBM <b>Ace of Sales</b></div>'
        '<p class="ace-sub">Sign in to continue</p></div>',
        unsafe_allow_html=True,
    )

    users = _load_users()
    if not users:
        st.error("Login is enabled but no users are configured (ACE_USERS).")
        st.stop()

    locked_until = st.session_state.get("auth_locked_until", 0.0)
    if time.time() < locked_until:
        st.error(f"Too many failed attempts. Try again in {int(locked_until - time.time())} s.")
        st.stop()

    with st.form("auth_form"):
        login = st.text_input("Email / login", placeholder="name@company.com").strip().lower()
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", width="stretch")

    if submitted:
        stored = users.get(login)
        # weryfikacja także dla nieistniejącego loginu — zbliżony czas odpowiedzi
        ok = verify_password(password, stored or hash_password("x")) and stored is not None
        if ok:
            st.session_state["auth_user"] = login
            st.session_state["auth_fails"] = 0
            st.session_state["auth_set_cookie"] = True
            st.session_state.pop("auth_logged_out", None)
            st.rerun()
        fails = st.session_state.get("auth_fails", 0) + 1
        st.session_state["auth_fails"] = fails
        if fails >= _MAX_FAILS:
            st.session_state["auth_locked_until"] = time.time() + _LOCK_SECONDS
            st.session_state["auth_fails"] = 0
        st.error("Incorrect login or password.")
    st.markdown('<div class="ace-foot">Internal use only · IBM Storage Sales</div>', unsafe_allow_html=True)
    st.stop()


if __name__ == "__main__":
    import getpass
    import sys

    user = (sys.argv[1] if len(sys.argv) > 1 else input("Login: ")).strip().lower()
    pw = getpass.getpass("Hasło: ")
    if pw != getpass.getpass("Powtórz hasło: "):
        sys.exit("Hasła się różnią.")
    print("\nWklej w Streamlit → Settings → Secrets, w sekcji [ACE_USERS]:\n")
    print(f'"{user}" = "{hash_password(pw)}"')
