from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import sqlite3, os, hashlib
from datetime import datetime

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = os.path.join(os.path.dirname(__file__), "coffee.db")

# ── Seed data ─────────────────────────────────────────────────────────
SEED_COFFEES = [
    {
        "name": "Ethiopian Yirgacheffe",
        "origin": "Ethiopia",
        "roast": "Light",
        "flavor": "Blueberry, jasmine, lemon zest",
        "description": "A floral, fruit-forward natural process with a sparkling acidity and wine-like complexity.",
        "emoji": "🫐",
        "price": 3.80,
    },
    {
        "name": "Colombian Huila",
        "origin": "Colombia",
        "roast": "Medium",
        "flavor": "Caramel, red apple, brown sugar",
        "description": "Grown at 1,700m in the Andes, this washed lot delivers clean sweetness and a velvety body.",
        "emoji": "🍎",
        "price": 3.50,
    },
    {
        "name": "Sumatra Mandheling",
        "origin": "Indonesia",
        "roast": "Dark",
        "flavor": "Dark chocolate, cedar, molasses",
        "description": "Wet-hulled and deeply earthy. Full-bodied with low acidity — built for espresso.",
        "emoji": "🍫",
        "price": 3.20,
    },
    {
        "name": "Kenya AA Nyeri",
        "origin": "Kenya",
        "roast": "Light-Medium",
        "flavor": "Blackcurrant, tomato, grapefruit",
        "description": "Double-fermented washed process. Bright and juicy with a syrupy finish.",
        "emoji": "🍇",
        "price": 4.10,
    },
    {
        "name": "Guatemala Antigua",
        "origin": "Guatemala",
        "roast": "Medium",
        "flavor": "Toffee, walnut, dried fruit",
        "description": "Volcanic soil and a dry microclimate produce exceptional sweetness and complexity.",
        "emoji": "🌋",
        "price": 3.40,
    },
    {
        "name": "Panama Geisha",
        "origin": "Panama",
        "roast": "Light",
        "flavor": "Peach, bergamot, white tea",
        "description": "The celebrated Geisha varietal at its finest — ethereal, delicate, and unforgettable.",
        "emoji": "🍑",
        "price": 6.50,
    },
    {
        "name": "Brazil Cerrado",
        "origin": "Brazil",
        "roast": "Medium-Dark",
        "flavor": "Peanut butter, milk chocolate, vanilla",
        "description": "Natural-processed on raised beds. Smooth, nutty, and endlessly approachable.",
        "emoji": "🥜",
        "price": 3.00,
    },
    {
        "name": "Costa Rica Tarrazú",
        "origin": "Costa Rica",
        "roast": "Medium",
        "flavor": "Honey, peach, almond",
        "description": "Honey-processed on micro-mill farms. Sweet and balanced with a silky mouthfeel.",
        "emoji": "🍯",
        "price": 3.70,
    },
]

# ── Database setup ────────────────────────────────────────────────────
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS coffees (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            origin      TEXT NOT NULL,
            roast       TEXT NOT NULL,
            flavor      TEXT NOT NULL,
            description TEXT NOT NULL,
            emoji       TEXT NOT NULL,
            price       REAL NOT NULL,
            votes       INTEGER DEFAULT 0,
            created_at  TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS vote_log (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            coffee_id  INTEGER NOT NULL,
            voted_at   TEXT NOT NULL,
            FOREIGN KEY (coffee_id) REFERENCES coffees(id)
        )
    """)
    conn.commit()

    # Seed only if empty
    count = conn.execute("SELECT COUNT(*) FROM coffees").fetchone()[0]
    if count == 0:
        now = datetime.utcnow().isoformat()
        for c in SEED_COFFEES:
            conn.execute(
                "INSERT INTO coffees (name,origin,roast,flavor,description,emoji,price,votes,created_at) VALUES (?,?,?,?,?,?,?,0,?)",
                (c["name"], c["origin"], c["roast"], c["flavor"], c["description"], c["emoji"], c["price"], now)
            )
        conn.commit()
    conn.close()

init_db()

# ── Models ────────────────────────────────────────────────────────────
class VoteResponse(BaseModel):
    id: int
    votes: int
    rank: int

# ── Routes ────────────────────────────────────────────────────────────
@app.get("/api/coffees")
def list_coffees():
    conn = get_conn()
    rows = conn.execute(
        "SELECT *, RANK() OVER (ORDER BY votes DESC) as rank FROM coffees ORDER BY votes DESC, name ASC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.post("/api/coffees/{coffee_id}/vote")
def vote(coffee_id: int):
    conn = get_conn()
    row = conn.execute("SELECT id, votes FROM coffees WHERE id = ?", (coffee_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Coffee not found")

    now = datetime.utcnow().isoformat()
    conn.execute("UPDATE coffees SET votes = votes + 1 WHERE id = ?", (coffee_id,))
    conn.execute("INSERT INTO vote_log (coffee_id, voted_at) VALUES (?, ?)", (coffee_id, now))
    conn.commit()

    updated = conn.execute("SELECT votes FROM coffees WHERE id = ?", (coffee_id,)).fetchone()
    rank_row = conn.execute(
        "SELECT RANK() OVER (ORDER BY votes DESC) as rank FROM coffees WHERE id = ?", (coffee_id,)
    ).fetchone()
    conn.close()

    return {"id": coffee_id, "votes": updated["votes"], "rank": rank_row["rank"] if rank_row else 1}

@app.post("/api/coffees/{coffee_id}/unvote")
def unvote(coffee_id: int):
    conn = get_conn()
    row = conn.execute("SELECT id, votes FROM coffees WHERE id = ?", (coffee_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Coffee not found")

    new_votes = max(0, row["votes"] - 1)
    conn.execute("UPDATE coffees SET votes = ? WHERE id = ?", (new_votes, coffee_id))
    conn.commit()

    rank_row = conn.execute(
        "SELECT RANK() OVER (ORDER BY votes DESC) as rank FROM coffees WHERE id = ?", (coffee_id,)
    ).fetchone()
    conn.close()

    return {"id": coffee_id, "votes": new_votes, "rank": rank_row["rank"] if rank_row else 1}

@app.get("/api/stats")
def stats():
    conn = get_conn()
    total_votes = conn.execute("SELECT SUM(votes) FROM coffees").fetchone()[0] or 0
    top = conn.execute("SELECT name, votes FROM coffees ORDER BY votes DESC LIMIT 1").fetchone()
    vote_trend = conn.execute(
        "SELECT strftime('%H', voted_at) as hour, COUNT(*) as count FROM vote_log GROUP BY hour ORDER BY hour"
    ).fetchall()
    conn.close()
    return {
        "total_votes": total_votes,
        "top_coffee": dict(top) if top else None,
        "vote_trend": [dict(r) for r in vote_trend],
    }

# Serve frontend
frontend_dir = os.path.join(os.path.dirname(__file__), "../frontend")
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")
