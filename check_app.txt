# COMPLETE app.py — Suche wahlweise: Over 1.5 (Full Time) oder Over 0.5 (First Half)
# - Sidebar: Suchmodus Selectbox ("FT Over1.5" oder "HT Over0.5")
# - Mode schaltet Extraktion, Historie-Rates und Score-Logik um
# - Rest: Filters, Goals-Option, HT-Option, Gewichtungen wie vorher

import streamlit as st
import requests
from datetime import date, datetime
from typing import List, Dict, Any, Optional

st.set_page_config(page_title="Fixtures + Over Search", layout="centered")
st.title("⚽ Suche: Over 1.5 (FT) oder Over 0.5 (HT)")

# -------------------------
# Konstanten
# -------------------------
BASE_URL = "https://v3.football.api-sports.io"
HEADERS_BASE = {"Accept": "application/json"}
TIMEOUT = 15

TARGET_LEAGUES = {
    78: "Bundesliga", 79: "2. Bundesliga", 80: "3. Liga",
    39: "Premier League", 40: "Championship", 41: "League One", 42: "League Two",
    140: "La Liga", 141: "La Liga 2", 135: "Serie A", 136: "Serie B",
    61: "Ligue 1", 62: "Ligue 2", 88: "Eredivisie", 89: "Eerste Divisie",
    94: "Primeira Liga", 95: "Liga Portugal 2", 106: "Ekstraklaska", 107: "I Liga",
    218: "Bundesliga (AT)", 219: "2. Liga (AT)", 203: "Fortuna Liga (CZ)",
    103: "Allsvenskan (SE)", 104: "Superettan (SE)", 45: "Superliga (DK)",
    244: "Veikkausliiga (FI)", 1031: "Eliteserien (NO)"
}
# zusätzliche Ligen (API-Football IDs)
TARGET_LEAGUES.update({
    235: "Egypt Premier League",
    2:   "UEFA Champions League",
    3:   "UEFA Europa League",
    848: "UEFA Conference League",
    128: "Argentina Primera División",
    71:  "Brazil Serie A",
    197: "Greece Super League",
    144: "Belgium Pro League",
    203: "Turkey Süper Lig",
    196: "Switzerland Super League"
})
# -------------------------
# UI Defaults
# -------------------------
api_key: Optional[str] = None
try:
    if "api" in st.secrets and "key" in st.secrets["api"]:
        api_key = st.secrets["api"]["key"]
except Exception:
    pass

if "ui" not in st.session_state:
    st.session_state["ui"] = {
        "selected_date": date.today(),
        "debug_mode": False,
        "min_odd": 1.20,
        "max_odd": 1.30,
        "bookmaker": "Betano",
        "ziel_gesamtquote": 50.0,
        "max_kombi_spiele": 5,
        "past_matches_n": 10,
        "use_home_away_goals": False,
        "goals_weight_pct": 25.0,
        "use_ht_over05": False,
        "ht_weight_pct": 15.0,
        "search_mode": "FT Over1.5",  # default
                "selected_leagues": list(TARGET_LEAGUES.keys())

    }

# -------------------------
# Sidebar
# -------------------------

with st.sidebar:
    st.header("⚙️ Einstellungen")

    st.session_state["ui"]["selected_date"] = st.date_input(
        "📅 Datum wählen", value=st.session_state["ui"]["selected_date"], key="ui_selected_date"
    )
    if not api_key:
        api_key = st.text_input("🔑 API Key (falls nicht in secrets.toml)", type="password", key="ui_api_key")

    st.divider()
    st.subheader("📂 Ligen")
    league_options = list(TARGET_LEAGUES.keys())
    st.session_state["ui"]["selected_leagues"] = st.multiselect(
        "Wähle Ligen",
        options=league_options,
        format_func=lambda x: TARGET_LEAGUES[x],
        default=st.session_state["ui"].get("selected_leagues", []),
        key="sidebar_selected_leagues"
    )
    if st.button("Alle Ligen auswählen"):
        st.session_state["ui"]["selected_leagues"] = league_options
        st.rerun()
    st.caption("Tipp: ❌ oben entfernt alle Ligen")

    st.divider()
    st.subheader("🔎 Suchmodus")
    st.session_state["ui"]["search_mode"] = st.selectbox(
        "Suchmodus wählen",
        ["FT Over1.5", "HT Over0.5"],
        index=["FT Over1.5", "HT Over0.5"].index(st.session_state["ui"].get("search_mode", "FT Over1.5")),
        key="ui_search_mode"
    )
    st.caption("FT Over1.5 = Über 1.5 Tore nach 90min. HT Over0.5 = Mind. 1 Tor zur Pause.")

    st.divider()
    st.subheader("🏦 Buchmacher")
    st.session_state["ui"]["bookmaker"] = st.selectbox(
        "Bevorzugter Anbieter",
        ["Betano", "Pinnacle", "1xBet", "Betfair", "10Bet"],
        index=["Betano", "Pinnacle", "1xBet", "Betfair", "10Bet"].index(
            st.session_state["ui"].get("bookmaker", "Betano")
        ),
        key="ui_bookmaker"
    )

    st.divider()
    st.subheader("🎯 Ziel & Kombi")
    st.session_state["ui"]["ziel_gesamtquote"] = st.slider(
        "Ziel Gesamtquote", 1.5, 500.0, value=st.session_state["ui"]["ziel_gesamtquote"], step=0.1, key="ui_slider_ziel"
    )
    st.session_state["ui"]["max_kombi_spiele"] = st.number_input(
        "Max. Spiele in Kombi", min_value=2, max_value=100,
        value=st.session_state["ui"]["max_kombi_spiele"], step=1, key="ui_num_max_kombi"
    )

    st.divider()
    st.subheader("🎯 Quotenbereich & Historie")
    st.session_state["ui"]["min_odd"] = st.number_input(
        "Min. Quote", min_value=1.0, max_value=100.0,
        value=st.session_state["ui"]["min_odd"], step=0.01, format="%.2f", key="ui_min_odd_input"
    )
    st.session_state["ui"]["max_odd"] = st.number_input(
        "Max. Quote", min_value=1.0, max_value=100.0,
        value=st.session_state["ui"]["max_odd"], step=0.01, format="%.2f", key="ui_max_odd_input"
    )
    st.session_state["ui"]["past_matches_n"] = st.slider(
        "Letzte Spiele (Historie)", min_value=3, max_value=30,
        value=st.session_state["ui"]["past_matches_n"], step=1, key="ui_past_n_input"
    )

    st.divider()
    st.subheader("⚙️ Zusätzliche Metriken")
    st.session_state["ui"]["use_home_away_goals"] = st.checkbox(
        "Heim/Auswärts Tore berücksichtigen (FT-Metrik)",
        value=st.session_state["ui"].get("use_home_away_goals", False),
        key="ui_use_home_away_goals"
    )
    st.session_state["ui"]["goals_weight_pct"] = st.slider(
        "Gewichtung Goals‑Metrik (%)",
        0, 100,
        value=int(st.session_state["ui"].get("goals_weight_pct", 25)),
        step=1,
        key="ui_goals_weight_pct"
    )

    st.divider()
    st.subheader("⚙️ Halbzeit (First Half) Optionen")
    st.session_state["ui"]["use_ht_over05"] = st.checkbox(
        "HT Over0.5 berücksichtigen (nur relevant bei HT-Modus)",
        value=st.session_state["ui"].get("use_ht_over05", False),
        key="ui_use_ht_over05"
    )
    st.session_state["ui"]["ht_weight_pct"] = st.slider(
        "Gewichtung HT‑Metric (%)",
        0, 100,
        value=int(st.session_state["ui"].get("ht_weight_pct", 15)),
        step=1,
        key="ui_ht_weight_pct"
    )

    st.divider()
    st.session_state["ui"]["debug_mode"] = st.checkbox(
        "🔍 Debug-Modus (Raw JSON anzeigen)", value=st.session_state["ui"]["debug_mode"], key="ui_debug_mode_sidebar"
    )

# -------------------------
# Lokale Variablen
# -------------------------
selected_date = st.session_state["ui"]["selected_date"]
debug_mode = st.session_state["ui"]["debug_mode"]
min_odd = st.session_state["ui"]["min_odd"]
max_odd = st.session_state["ui"]["max_odd"]
past_matches_n = st.session_state["ui"]["past_matches_n"]
PREFERRED_BOOKMAKER = st.session_state["ui"].get("bookmaker", "Betano")
ziel_gesamtquote = st.session_state["ui"]["ziel_gesamtquote"]
max_kombi_spiele = st.session_state["ui"]["max_kombi_spiele"]
use_goals = st.session_state["ui"].get("use_home_away_goals", False)
goals_weight_pct = float(st.session_state["ui"].get("goals_weight_pct", 25)) / 100.0
use_ht_over05 = st.session_state["ui"].get("use_ht_over05", False)
ht_weight_pct = float(st.session_state["ui"].get("ht_weight_pct", 15)) / 100.0
search_mode = st.session_state["ui"].get("search_mode", "FT Over1.5")

# -------------------------
# HTTP Helper
# -------------------------
def request_json(url: str, key: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
    headers = {**HEADERS_BASE, "x-apisports-key": key}
    r = requests.get(url, headers=headers, params=params or {}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def fetch_fixtures(key: str, target_date: date) -> List[Dict[str, Any]]:
    ds = target_date.strftime("%Y-%m-%d")
    j = request_json(f"{BASE_URL}/fixtures", key, params={"date": ds})
    items = []
    for it in j.get("response", []) or []:
        league = it.get("league", {}) or {}
        fixture = it.get("fixture", {}) or {}
        teams = it.get("teams", {}) or {}
        iso = fixture.get("date")
        try:
            time_str = datetime.fromisoformat(iso.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M UTC") if iso else ""
        except Exception:
            time_str = iso or ""
        items.append({
            "fixture_id": fixture.get("id"),
            "competition": league.get("name"),
            "league_id": league.get("id"),
            "country": league.get("country"),
            "time": time_str,
            "home": teams.get("home", {}).get("name"),
            "away": teams.get("away", {}).get("name"),
            "home_id": teams.get("home", {}).get("id"),
            "away_id": teams.get("away", {}).get("id"),
            "home_logo": teams.get("home", {}).get("logo"),
            "away_logo": teams.get("away", {}).get("logo"),
        })
    return items

def fetch_odds_raw(key: str, fixture_id: int) -> Dict[str, Any]:
    return request_json(f"{BASE_URL}/odds", key, params={"fixture": fixture_id})

def extract_over_under_15_for_bookmaker(j: Dict[str, Any], bookmaker_name: str) -> List[Dict[str, Any]]:
    def to_float(x):
        try: return float(str(x).strip().replace(",", "."))
        except: return None
    results = []
    for item in j.get("response", []) or []:
        for bm in item.get("bookmakers", []) or []:
            if (bm.get("name") or "").strip() != bookmaker_name:
                continue
            for bet in bm.get("bets", []) or []:
                name = (bet.get("name") or "").lower()
                if "over/under" not in name and "goals over/under" not in name:
                    continue
                if any(x in name for x in ["first", "second", "half", "home", "away", "team"]):
                    continue
                for val in bet.get("values", []) or []:
                    v = (val.get("value") or "").lower().strip()
                    odd = to_float(val.get("odd"))
                    if odd is None:
                        continue
                    if v in ("over 1.5", "over 1.50"):
                        results.append({"direction": "Over", "odd": odd})
                    elif v in ("under 1.5", "under 1.50"):
                        results.append({"direction": "Under", "odd": odd})
    return results

def extract_over_05_first_half(j: Dict[str, Any], bookmaker_name: str) -> Optional[float]:
    def to_float(x):
        try: return float(str(x).strip().replace(",", "."))
        except: return None
    for item in j.get("response", []) or []:
        for bm in item.get("bookmakers", []) or []:
            if (bm.get("name") or "").strip() != bookmaker_name:
                continue
            for bet in bm.get("bets", []) or []:
                name = (bet.get("name") or "").lower()
                # suche explizit First Half / Half-Time Märkte
                if "first half" not in name and "half-time" not in name and "half" not in name:
                    continue
                if "over/under" not in name and "goals over/under" not in name and "over" not in name:
                    continue
                for val in bet.get("values", []) or []:
                    v = (val.get("value") or "").lower().strip()
                    odd = to_float(val.get("odd"))
                    if odd is None:
                        continue
                    if v in ("over 0.5", "over 0.50"):
                        return odd
    return None

# -------------------------
# Historie / Team Cache
# -------------------------
if "team_cache" not in st.session_state:
    st.session_state["team_cache"] = {}

def fetch_team_last_fixtures(key: str, team_id: int, last: int) -> List[Dict[str, Any]]:
    j = request_json(f"{BASE_URL}/fixtures", key, params={"team": team_id, "last": last})
    return j.get("response", []) if isinstance(j, dict) else []

def get_team_history_cached(key: str, team_id: int, last: int) -> List[Dict[str, Any]]:
    cache_key = (team_id, last)
    cache = st.session_state["team_cache"]
    if cache_key in cache:
        return cache[cache_key]
    data = fetch_team_last_fixtures(key, team_id, last)
    cache[cache_key] = data
    return data

def compute_over_rate_last_n(key: str, team_id: Optional[int], n: int) -> Optional[float]:
    if not team_id:
        return None
    fixtures = get_team_history_cached(key, team_id, n)
    total = 0
    count = 0
    for f in fixtures:
        gh = f.get("goals", {}).get("home")
        ga = f.get("goals", {}).get("away")
        if gh is None or ga is None:
            continue
        total += 1
        if (gh + ga) > 1.5:
            count += 1
    return round(100.0 * count / total, 1) if total else None

# Home/Away match stats (FT)
def compute_home_match_stats(key: str, team_id: Optional[int], n: int) -> Optional[Dict[str, Any]]:
    if not team_id:
        return None
    fixtures = get_team_history_cached(key, team_id, n)
    scored = conceded = count = over_count = 0
    for f in fixtures:
        teams = f.get("teams") or {}
        gh = f.get("goals", {}).get("home")
        ga = f.get("goals", {}).get("away")
        if gh is None or ga is None:
            continue
        is_home = (teams.get("home", {}).get("id") == team_id)
        if not is_home:
            continue
        scored += gh
        conceded += ga
        count += 1
        if (gh + ga) > 1.5:
            over_count += 1
    if count == 0:
        return None
    return {
        "matches": count,
        "avg_scored_home": round(scored / count, 3),
        "avg_conceded_home": round(conceded / count, 3),
        "over_count_home": over_count,
        "over_rate_home": round(100.0 * over_count / count, 1)
    }

def compute_away_match_stats(key: str, team_id: Optional[int], n: int) -> Optional[Dict[str, Any]]:
    if not team_id:
        return None
    fixtures = get_team_history_cached(key, team_id, n)
    scored = conceded = count = over_count = 0
    for f in fixtures:
        teams = f.get("teams") or {}
        gh = f.get("goals", {}).get("home")
        ga = f.get("goals", {}).get("away")
        if gh is None or ga is None:
            continue
        is_away = (teams.get("away", {}).get("id") == team_id)
        if not is_away:
            continue
        scored += ga
        conceded += gh
        count += 1
        if (gh + ga) > 1.5:
            over_count += 1
    if count == 0:
        return None
    return {
        "matches": count,
        "avg_scored_away": round(scored / count, 3),
        "avg_conceded_away": round(conceded / count, 3),
        "over_count_away": over_count,
        "over_rate_away": round(100.0 * over_count / count, 1)
    }

# HT Over0.5 rates
def compute_home_ht_over05_rate(key: str, team_id: Optional[int], n: int) -> Optional[float]:
    if not team_id:
        return None
    fixtures = get_team_history_cached(key, team_id, n)
    total = 0
    count = 0
    for f in fixtures:
        teams = f.get("teams") or {}
        ht = f.get("score", {}).get("halftime", {})
        gh = ht.get("home")
        ga = ht.get("away")
        if gh is None or ga is None:
            continue
        is_home = (teams.get("home", {}).get("id") == team_id)
        if not is_home:
            continue
        total += 1
        if (gh + ga) > 0:
            count += 1
    return round(100.0 * count / total, 1) if total else None

def compute_away_ht_over05_rate(key: str, team_id: Optional[int], n: int) -> Optional[float]:
    if not team_id:
        return None
    fixtures = get_team_history_cached(key, team_id, n)
    total = 0
    count = 0
    for f in fixtures:
        teams = f.get("teams") or {}
        ht = f.get("score", {}).get("halftime", {})
        gh = ht.get("home")
        ga = ht.get("away")
        if gh is None or ga is None:
            continue
        is_away = (teams.get("away", {}).get("id") == team_id)
        if not is_away:
            continue
        total += 1
        if (gh + ga) > 0:
            count += 1
    return round(100.0 * count / total, 1) if total else None

# -------------------------
# Score & Metrics
# -------------------------
def score_from_history(home_rate: Optional[float], away_rate: Optional[float]) -> float:
    r_home = (home_rate or 0.0) / 100.0
    r_away = (away_rate or 0.0) / 100.0
    r_avg = (r_home + r_away) / 2.0
    return round(100.0 * max(0.0, min(1.0, r_avg)), 1)

def compute_goals_metric(home_stats: Optional[Dict[str, Any]], away_stats: Optional[Dict[str, Any]]) -> Optional[float]:
    if not home_stats or not away_stats:
        return None
    over_home = (home_stats.get("over_rate_home", 0.0)) / 100.0
    over_away = (away_stats.get("over_rate_away", 0.0)) / 100.0
    over_avg = (over_home + over_away) / 2.0
    scored_home = home_stats.get("avg_scored_home", 0.0)
    conceded_away = away_stats.get("avg_conceded_away", 0.0)
    raw_gap = scored_home - conceded_away
    norm_gap = max(-3.0, min(3.0, raw_gap)) / 3.0
    metric = 0.5 * over_avg + 0.5 * ((norm_gap + 1.0) / 2.0)
    return max(0.0, min(1.0, metric))

def compute_ht_metric(home_ht_rate: Optional[float], away_ht_rate: Optional[float]) -> Optional[float]:
    if home_ht_rate is None or away_ht_rate is None:
        return None
    val = ((home_ht_rate or 0.0) + (away_ht_rate or 0.0)) / 200.0
    return max(0.0, min(1.0, val))

def colored_percent_html(percent: float) -> str:
    p = int(round(max(0, min(100, percent))))
    if p < 60:
        color = "#E02424"
    elif p < 85:
        color = "#F0A500"
    else:
        color = "#2ECC71"
    return f'<span style="color:{color}; font-weight:700;">{p}%</span>'

# -------------------------
# Session Cache
# -------------------------
if "api_cache" not in st.session_state:
    st.session_state["api_cache"] = {"fixtures": None, "date": None}

# -------------------------
# Matches laden
# -------------------------
if st.button("Matches laden", key="btn_matches_laden"):
    if not api_key:
        st.error("Bitte API Key eingeben.")
    else:
        st.session_state["team_cache"].clear()
        fixtures = fetch_fixtures(api_key.strip(), selected_date)
        st.session_state["api_cache"]["fixtures"] = fixtures
        st.session_state["api_cache"]["date"] = selected_date.strftime("%Y-%m-%d")
        st.success(f"{len(fixtures)} Matches geladen")

# -------------------------
# Hauptbereich
# -------------------------
cache = st.session_state["api_cache"]
if api_key and cache.get("fixtures") and cache.get("date") == selected_date.strftime("%Y-%m-%d"):
    fixtures = cache["fixtures"]

    selected_ids = st.session_state["ui"].get("selected_leagues", [])
    if not selected_ids:
        st.info("Keine Liga ausgewählt. Alle Ligen werden berücksichtigt.")
    else:
        st.write(f"Ausgewählte Ligen: {', '.join(TARGET_LEAGUES[i] for i in selected_ids)}")

    filtered = [f for f in fixtures if f["league_id"] in selected_ids] if selected_ids else fixtures
    if not filtered:
        st.info("Keine Fixtures in den ausgewählten Ligen.")
    else:
        st.write(f"Gefilterte Spiele: {len(filtered)}")

        bewertete_spiele = []
        progress_bar = st.progress(0)
        status_text = st.empty()
        kombi_below_loader = st.empty()
        total = len(filtered)

        with st.spinner("Analysiere Spiele und Quoten…"):
            for idx, m in enumerate(filtered, start=1):
                row = st.container()
                with row:
                    c_logo_l, c_main, c_logo_r = st.columns([1, 6, 1])
                    with c_logo_l:
                        if m.get("home_logo"):
                            st.image(m["home_logo"], width=40)
                    with c_main:
                        st.markdown(f"**{m['competition']}** — {m['time']}")
                        st.markdown(f"**{m['home']}** vs **{m['away']}**")
                    with c_logo_r:
                        if m.get("away_logo"):
                            st.image(m["away_logo"], width=40)

                    try:
                        raw = fetch_odds_raw(api_key.strip(), m["fixture_id"])
                        if debug_mode:
                            st.json(raw)

                        # je nach Modus unterschiedliche Extraktion / Filter / Basis-Rates
                        if search_mode == "FT Over1.5":
                            cleaned = extract_over_under_15_for_bookmaker(raw, PREFERRED_BOOKMAKER) or []
                            over_items = [x for x in cleaned if x.get("direction") == "Over" and min_odd <= x.get("odd", 0) <= max_odd]
                            # FT history
                            home_stats = compute_home_match_stats(api_key.strip(), m.get("home_id"), past_matches_n)
                            away_stats = compute_away_match_stats(api_key.strip(), m.get("away_id"), past_matches_n)
                            home_over_rate = home_stats.get("over_rate_home") if home_stats else None
                            away_over_rate = away_stats.get("over_rate_away") if away_stats else None
                            # compute metrics
                            goals_metric_val = compute_goals_metric(home_stats, away_stats) if use_goals else None
                            ht_metric_val = None
                        else:  # HT Over0.5
                            ht_odd = extract_over_05_first_half(raw, PREFERRED_BOOKMAKER)
                            over_items = []
                            if ht_odd is not None and min_odd <= ht_odd <= max_odd:
                                over_items = [{"direction": "HT_Over", "odd": ht_odd}]
                            # HT history rates
                            home_over_rate = compute_home_ht_over05_rate(api_key.strip(), m.get("home_id"), past_matches_n)
                            away_over_rate = compute_away_ht_over05_rate(api_key.strip(), m.get("away_id"), past_matches_n)
                            # metrics
                            goals_metric_val = compute_goals_metric(
                                compute_home_match_stats(api_key.strip(), m.get("home_id"), past_matches_n),
                                compute_away_match_stats(api_key.strip(), m.get("away_id"), past_matches_n)
                            ) if use_goals else None
                            ht_metric_val = compute_ht_metric(home_over_rate, away_over_rate) if use_ht_over05 else None

                        if over_items:
                            # base score from appropriate history rates
                            base_score = score_from_history(home_over_rate, away_over_rate)
                            # convert optional metrics to pct
                            goals_metric_pct = round(100.0 * goals_metric_val, 1) if (goals_metric_val is not None) else None
                            ht_metric_pct = round(100.0 * ht_metric_val, 1) if (ht_metric_val is not None) else None

                            # mixing weights:
                            # priority: apply HT weight if used, Goals weight if used, rest -> base_score
                            remaining = 1.0
                            final = 0.0
                            if use_ht_over05 and ht_metric_val is not None:
                                final += ht_weight_pct * ht_metric_pct
                                remaining -= ht_weight_pct
                            if use_goals and goals_metric_val is not None:
                                final += goals_weight_pct * goals_metric_pct
                                remaining -= goals_weight_pct
                            final += remaining * base_score
                            final_score = round(max(0.0, min(100.0, final)), 1)

                            # display texts adjusted by mode
                            if search_mode == "FT Over1.5":
                                mode_label = "Over 1.5 (FT)"
                                odds_display = over_items[0]["odd"]
                                hist_text = f"Letzte {past_matches_n}: Home Over {home_over_rate or '—'}% • Away Over {away_over_rate or '—'}%"
                            else:
                                mode_label = "Over 0.5 (HT)"
                                odds_display = over_items[0]["odd"]
                                hist_text = f"Letzte {past_matches_n} HT: Home HT‑Over {home_over_rate or '—'}% • Away HT‑Over {away_over_rate or '—'}%"

                            # goals/ht info
                            goals_text = ""
                            hs = compute_home_match_stats(api_key.strip(), m.get("home_id"), past_matches_n)
                            as_ = compute_away_match_stats(api_key.strip(), m.get("away_id"), past_matches_n)
                            if hs:
                                goals_text += f"Home: Sc {hs['avg_scored_home']} / Cd {hs['avg_conceded_home']} • Over {hs['over_rate_home']}%"
                            else:
                                goals_text += "Home: —"
                            goals_text += "  •  "
                            if as_:
                                goals_text += f"Away: Sc {as_['avg_scored_away']} / Cd {as_['avg_conceded_away']} • Over {as_['over_rate_away']}%"
                            else:
                                goals_text += "Away: —"
                            ht_text = ""
                            if search_mode == "HT Over0.5" and use_ht_over05:
                                ht_text = f" • HT Metric: {ht_metric_pct or '—'}% (Gewicht {int(ht_weight_pct*100)}%)"

                            score_display = colored_percent_html(final_score)
                            goals_info = f"Goals‑Metric: {goals_metric_pct or '—'}% • Gewicht Goals: {int(goals_weight_pct*100)}%"
                            ht_info = f"HT‑Metric: {ht_metric_pct or '—'}% • Gewicht HT: {int(ht_weight_pct*100)}%"

                            st.markdown(
                                f"{mode_label}: {odds_display} • Score: {score_display}<br/>{hist_text}{ht_text}<br/>{goals_info} • {ht_info}<br/>{goals_text}",
                                unsafe_allow_html=True
                            )

                            # store for kombi
                            m["quote"] = odds_display
                            m["score_pct"] = final_score
                            m["home_stats"] = hs
                            m["away_stats"] = as_
                            if search_mode == "HT Over0.5":
                                m["home_ht_rate"] = home_over_rate
                                m["away_ht_rate"] = away_over_rate
                            bewertete_spiele.append(m)
                        else:
                            st.info("Keine passende Quote im gewünschten Bereich gefunden")
                    except Exception as e:
                        st.error(f"Fehler bei Spielanalyse: {e}")

                # progress
                progress = int(idx / total * 100)
                progress_bar.progress(progress)
                if bewertete_spiele:
                    current_gesamt = 1.0
                    for b in bewertete_spiele:
                        current_gesamt *= b.get("quote", 1.0)
                    status_text.text(f"Analysiere Spiel {idx} von {total} ... • Zwischen-Gesamtquote: {round(current_gesamt,2)}")
                else:
                    status_text.text(f"Analysiere Spiel {idx} von {total} ... • Zwischen-Gesamtquote: —")

        status_text.text("Analyse abgeschlossen ✅")

        # Kombi: nach Score sortieren
        beste_kombi = sorted(bewertete_spiele, key=lambda x: x.get("score_pct", 0), reverse=True)[:int(max_kombi_spiele)]
        with kombi_below_loader.container():
            if beste_kombi:
                st.markdown("### 📦 Kombi‑Vorschlag")
                gesamt = 1.0
                for m in beste_kombi:
                    gesamt *= m.get("quote", 1.0)
                    cl, cm, cr = st.columns([1, 7, 1])
                    with cl:
                        if m.get("home_logo"):
                            st.image(m["home_logo"], width=36)
                    with cm:
                        st.markdown(f"**{m['home']}** vs **{m['away']}** • Quote @ {m.get('quote')}")
                        hist_line = f"Letzte {past_matches_n}"
                        if search_mode == "FT Over1.5":
                            hist_line += f": Home {m.get('home_stats',{}).get('over_rate_home','—')}% • Away {m.get('away_stats',{}).get('over_rate_away','—')}%"
                        else:
                            hist_line += f" HT: Home {m.get('home_ht_rate','—')}% • Away {m.get('away_ht_rate','—')}%"
                        goals_txt = ""
                        hs = m.get("home_stats"); as_ = m.get("away_stats")
                        if hs:
                            goals_txt += f"Home Sc {hs.get('avg_scored_home')} / Cd {hs.get('avg_conceded_home')} • Over {hs.get('over_rate_home')}%"
                        else:
                            goals_txt += "Home: —"
                        goals_txt += "  •  "
                        if as_:
                            goals_txt += f"Away Sc {as_.get('avg_scored_away')} / Cd {as_.get('avg_conceded_away')} • Over {as_.get('over_rate_away')}%"
                        else:
                            goals_txt += "Away: —"
                        st.markdown(f"Score: {colored_percent_html(m.get('score_pct',0))}<br/>{hist_line}<br/>{goals_txt}", unsafe_allow_html=True)
                    with cr:
                        if m.get("away_logo"):
                            st.image(m["away_logo"], width=36)
                    st.divider()
                st.success(f"Gesamtquote der Auswahl: {round(gesamt,2)} • Ziel: {ziel_gesamtquote} • {len(beste_kombi)} Spiele")
            else:
                st.warning("Keine passende Kombination gefunden.")
else:
    st.info("Bitte API Key setzen und 'Matches laden' klicken.")
