# ☕ The Cupping Board — Coffee Rating App

A full-stack voting application where users rate 8 single-origin coffees. Each vote button triggers a POST request, increments the count in SQLite, and the UI reflects the updated ranking in real time.

## Project Structure

```
coffee/
├── backend/
│   ├── main.py       # FastAPI app + SQLite with vote logic
│   └── coffee.db     # Auto-created on first run
├── frontend/
│   └── index.html    # Single-page UI
└── requirements.txt
```

## Setup & Run

```bash
# 1. Install
cd coffee
pip install -r requirements.txt

# 2. Start server
cd backend
uvicorn main:app --reload --port 8000

# 3. Open
http://localhost:8000
```

---

## API Reference

| Method | Endpoint                       | Description                        |
|--------|--------------------------------|------------------------------------|
| GET    | /api/coffees                   | List all coffees sorted by votes   |
| POST   | /api/coffees/{id}/vote         | Increment vote count by 1          |
| POST   | /api/coffees/{id}/unvote       | Decrement vote count (min 0)       |
| GET    | /api/stats                     | Total votes, top coffee, trend     |

### Vote response
```json
{ "id": 1, "votes": 14, "rank": 1 }
```

---

## Key Concepts Demonstrated

- **Database UPDATE** — `UPDATE coffees SET votes = votes + 1 WHERE id = ?`
- **Vote log table** — every vote is recorded with a timestamp for analytics
- **Window function** — `RANK() OVER (ORDER BY votes DESC)` for live rankings
- **Optimistic UI** — count animates immediately; re-renders on server response
- **Toggle votes** — voted state persisted in `localStorage`; unvote decrements DB
- **Filter & sort** — client-side filtering by roast level; sorting by votes/name/price
