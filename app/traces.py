"""Recent requests with time, tokens and estimated cost. No message text is returned."""
import os


def estimate_cost(tokens_in, tokens_out):
    """US dollars at the prices per million tokens set in .env (0 if not set)."""
    price_in = float(os.environ.get("PRICE_IN_PER_M") or 0)
    price_out = float(os.environ.get("PRICE_OUT_PER_M") or 0)
    return round(((tokens_in or 0) * price_in + (tokens_out or 0) * price_out) / 1_000_000, 6)


def recent(conn, limit=20):
    rows = conn.execute(
        "SELECT created_at, latency_ms, tokens_in, tokens_out FROM messages "
        "WHERE role = 'assistant' AND latency_ms IS NOT NULL ORDER BY id DESC LIMIT %s",
        (limit,)).fetchall()
    return [{"time": str(t), "latency_ms": ms, "tokens_in": i, "tokens_out": o,
             "cost_usd": estimate_cost(i, o)} for t, ms, i, o in rows]