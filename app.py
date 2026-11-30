import random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

# -----------------------------
# Jackpot - Streamlit edition
# -----------------------------
DB_PATH = Path(__file__).with_name("jackpot.db")
SYMBOLS = ["🍒", "💎", "🍀", "🔔", "⭐", "7️⃣"]
MAX_SPINS = 3
GUARANTEED_PLAYERS = {3, 5, 7}

st.set_page_config(page_title="Jackpot", page_icon="🎰", layout="centered")

st.markdown(
    """
    <style>
    .stApp { background: linear-gradient(145deg, #21113f 0%, #38205d 55%, #201139 100%); color: #fff8e7; }
    h1, h2, h3, p, label { color: #fff8e7 !important; }
    .jackpot-title { text-align:center; color:#f6d36b; font-size:3rem; font-weight:900; letter-spacing:2px; }
    .jackpot-subtitle { text-align:center; color:#fff0c2; margin-bottom:1.2rem; }
    .reel { background:#fff8e7; color:#24143e; border:4px solid #e8bd4e; border-radius:18px;
            padding:18px 4px; text-align:center; font-size:2.7rem; min-height:88px; }
    .score-panel { background:rgba(255,255,255,.10); border:1px solid #d7b65b; border-radius:14px;
                   padding:12px 16px; text-align:center; }
    div.stButton > button { background:#e8bd4e; color:#24143e; border:0; border-radius:12px;
                            font-weight:800; min-height:3rem; }
    div.stButton > button:hover { background:#f5d779; color:#24143e; border:0; }
    </style>
    """,
    unsafe_allow_html=True,
)

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_name TEXT NOT NULL,
                player_number INTEGER NOT NULL,
                score INTEGER NOT NULL,
                spins INTEGER NOT NULL,
                jackpots INTEGER NOT NULL,
                played_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS game_meta (
                key TEXT PRIMARY KEY,
                value INTEGER NOT NULL
            )
        """)
        conn.execute(
            "INSERT OR IGNORE INTO game_meta (key, value) VALUES ('total_players', 0)"
        )

def register_player(name):
    # Atomic counter so two players joining at once receive different numbers.
    with get_connection() as conn:
        conn.execute("BEGIN IMMEDIATE")
        current = conn.execute(
            "SELECT value FROM game_meta WHERE key='total_players'"
        ).fetchone()[0]
        number = current + 1
        conn.execute(
            "UPDATE game_meta SET value=? WHERE key='total_players'", (number,)
        )
        conn.commit()
    return number

def save_score(name, number, score, spins, jackpots):
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO players
               (player_name, player_number, score, spins, jackpots, played_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, number, score, spins, jackpots,
             datetime.now(timezone.utc).isoformat(timespec="seconds"))
        )
        conn.commit()

def get_leaderboard():
    with get_connection() as conn:
        return conn.execute(
            """SELECT player_name, score, spins, jackpots
               FROM players
               ORDER BY score DESC, jackpots DESC, spins ASC, id ASC
               LIMIT 10"""
        ).fetchall()

def get_player_count():
    with get_connection() as conn:
        row = conn.execute(
            "SELECT value FROM game_meta WHERE key='total_players'"
        ).fetchone()
        return row[0] if row else 0

def calculate_points(reels):
    if reels[0] == reels[1] == reels[2]:
        return (1000 if reels[0] == "💎" else 500), "JACKPOT! Three matching symbols!", True
    if len(set(reels)) == 2:
        return 100, "Two matching symbols! +100 points", False
    return 0, "No match this time. +0 points", False

def finish_current_game():
    if st.session_state.get("player_number") is not None and not st.session_state.get("saved"):
        if st.session_state.spins > 0:
            save_score(
                st.session_state.player_name,
                st.session_state.player_number,
                st.session_state.score,
                st.session_state.spins,
                st.session_state.jackpots,
            )
        st.session_state.saved = True

initialize_database()

st.markdown('<div class="jackpot-title">🎰 JACKPOT 🎰</div>', unsafe_allow_html=True)
st.markdown('<div class="jackpot-subtitle">Three spins. One chance to hit the jackpot!</div>', unsafe_allow_html=True)

if "player_number" not in st.session_state:
    st.session_state.player_number = None
    st.session_state.player_name = ""
    st.session_state.spins = 0
    st.session_state.score = 0
    st.session_state.jackpots = 0
    st.session_state.reels = ["❔", "❔", "❔"]
    st.session_state.message = "Enter your name to start playing!"
    st.session_state.saved = False
    st.session_state.game_over = False

with st.container():
    st.markdown(
        f'<div class="score-panel">🌟 <b>{get_player_count()}</b> players have started playing</div>',
        unsafe_allow_html=True
    )

if st.session_state.player_number is None:
    name = st.text_input("Player name", max_chars=20, placeholder="Enter your name")
    if st.button("START PLAYING", use_container_width=True):
        clean_name = name.strip()
        if not clean_name:
            st.warning("Please enter a name first.")
        else:
            st.session_state.player_name = clean_name
            st.session_state.player_number = register_player(clean_name)
            st.session_state.message = f"Welcome, {clean_name}! You are player #{st.session_state.player_number}."
            st.rerun()
else:
    st.markdown(
        f'<div class="score-panel">Player <b>#{st.session_state.player_number}</b> · '
        f'<b>{st.session_state.player_name}</b><br>Score: <b>{st.session_state.score}</b> points '
        f'· Spins: <b>{st.session_state.spins}/{MAX_SPINS}</b></div>',
        unsafe_allow_html=True
    )
    st.write("")
    reel_cols = st.columns(3)
    for col, symbol in zip(reel_cols, st.session_state.reels):
        with col:
            st.markdown(f'<div class="reel">{symbol}</div>', unsafe_allow_html=True)

    st.info(st.session_state.message)

    if not st.session_state.game_over:
        if st.button("🎰 SPIN!", use_container_width=True):
            next_spin = st.session_state.spins + 1
            if next_spin == 1 and st.session_state.player_number in GUARANTEED_PLAYERS:
                lucky_symbol = random.choice(SYMBOLS)
                reels = [lucky_symbol, lucky_symbol, lucky_symbol]
            else:
                reels = [random.choice(SYMBOLS) for _ in range(3)]

            points, message, jackpot = calculate_points(reels)
            st.session_state.reels = reels
            st.session_state.spins = next_spin
            st.session_state.score += points
            if jackpot:
                st.session_state.jackpots += 1
            st.session_state.message = f"{message} You earned {points} points."
            if st.session_state.spins == MAX_SPINS:
                st.session_state.game_over = True
                save_score(
                    st.session_state.player_name,
                    st.session_state.player_number,
                    st.session_state.score,
                    st.session_state.spins,
                    st.session_state.jackpots,
                )
                st.session_state.saved = True
            st.rerun()
    else:
        st.success(f"Game over! Your final score is {st.session_state.score} points.")
        if st.button("PLAY AGAIN", use_container_width=True):
            st.session_state.player_number = None
            st.session_state.player_name = ""
            st.session_state.spins = 0
            st.session_state.score = 0
            st.session_state.jackpots = 0
            st.session_state.reels = ["❔", "❔", "❔"]
            st.session_state.message = "Enter your name to start playing!"
            st.session_state.saved = False
            st.session_state.game_over = False
            st.rerun()

st.markdown("---")
st.subheader("🏆 Global Leaderboard")
st.caption("Top 10 scores from players using this game.")
leaderboard = get_leaderboard()
if leaderboard:
    for rank, (player, score, spins, jackpots) in enumerate(leaderboard, start=1):
        medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, f"**{rank}.**")
        st.markdown(
            f"{medal} **{player}** — {score} points "
            f"<span style='color:#e8bd4e'>· {jackpots} jackpot(s)</span>",
            unsafe_allow_html=True
        )
else:
    st.write("No scores yet. Be the first to play!")

st.caption("Jackpot is a class project game. Points are for fun and have no cash value.")
