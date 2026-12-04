"""Rule-based baseline: handles a fixed set of common question shapes. Returns None if it cannot answer."""
import re

REV = "SUM(oi.quantity * p.price)"
JOIN_REV = "FROM order_items oi JOIN products p ON p.id = oi.product_id JOIN orders o ON o.id = oi.order_id WHERE o.status = 'completed'"


def _n(q, default=5):
    m = re.search(r"top (\d+)", q)
    return int(m.group(1)) if m else default


def generate(question: str):
    q = question.lower().strip().rstrip("?")
    m = re.fullmatch(r"how many (?:(completed|cancelled|returned) )?(customers|orders|products)(?: are there| in total| do we have)?", q)
    if m:
        status, t = m.groups()
        if status and t != "orders":
            return None
        return f"SELECT COUNT(*) FROM orders WHERE status = '{status}'" if status else f"SELECT COUNT(*) FROM {t}"
    if "average order value" in q:
        return (f"SELECT ROUND({REV} * 1.0 / COUNT(DISTINCT o.id), 2) {JOIN_REV}")
    if re.search(r"total revenue$|^what is the total revenue|^total revenue", q) and " by " not in q:
        return f"SELECT ROUND({REV}, 2) {JOIN_REV}"
    m = re.search(r"revenue (?:by|per) (category|country)", q)
    if m:
        if m.group(1) == "category":
            return f"SELECT p.category, ROUND({REV}, 2) AS revenue {JOIN_REV} GROUP BY p.category ORDER BY revenue DESC"
        return (f"SELECT c.country, ROUND({REV}, 2) AS revenue {JOIN_REV.replace('WHERE', 'JOIN customers c ON c.id = o.customer_id WHERE')} "
                f"GROUP BY c.country ORDER BY revenue DESC")
    if re.search(r"top \d+ products by revenue|best[- ]selling products by revenue", q):
        return f"SELECT p.name, ROUND({REV}, 2) AS revenue {JOIN_REV} GROUP BY p.id ORDER BY revenue DESC LIMIT {_n(q)}"
    if re.search(r"top \d+ products by (units|quantity)", q):
        return f"SELECT p.name, SUM(oi.quantity) AS units {JOIN_REV} GROUP BY p.id ORDER BY units DESC LIMIT {_n(q)}"
    if re.search(r"orders (?:by|per) status", q):
        return "SELECT status, COUNT(*) AS orders FROM orders GROUP BY status ORDER BY orders DESC"
    if re.search(r"customers (?:by|per) country", q):
        return "SELECT country, COUNT(*) AS customers FROM customers GROUP BY country ORDER BY customers DESC"
    if re.search(r"(orders|revenue) (?:by|per) month", q):
        if q.startswith("revenue") or "revenue" in q:
            return (f"SELECT strftime('%Y-%m', o.order_date) AS month, ROUND({REV}, 2) AS revenue {JOIN_REV} GROUP BY month ORDER BY month")
        return "SELECT strftime('%Y-%m', order_date) AS month, COUNT(*) AS orders FROM orders GROUP BY month ORDER BY month"
    return None
