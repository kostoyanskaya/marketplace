WITH lots AS (
    SELECT id, product_id, unit_cost,
           SUM(qty) OVER w - qty AS start_q,
           SUM(qty) OVER w       AS end_q
    FROM receipts
    WINDOW w AS (PARTITION BY product_id ORDER BY date, id)
),
sold AS (
    SELECT id, product_id, marketplace, date, qty, price,
           SUM(qty) OVER w - qty AS start_q,
           SUM(qty) OVER w       AS end_q
    FROM sales
    WINDOW w AS (PARTITION BY product_id ORDER BY date, id)
),
cost AS (
    SELECT s.id AS sale_id,
           SUM((MIN(s.end_q, l.end_q) - MAX(s.start_q, l.start_q))
               * l.unit_cost) AS cogs
    FROM sold s
    JOIN lots l ON l.product_id = s.product_id
               AND l.start_q < s.end_q
               AND l.end_q > s.start_q
    GROUP BY s.id
),
spend AS (
    SELECT sale_id, SUM(amount) AS expenses
    FROM expenses
    WHERE sale_id IS NOT NULL
    GROUP BY sale_id
)
SELECT p.name                                   AS product,
       s.marketplace                            AS marketplace,
       SUM(s.qty)                               AS units,
       SUM(s.qty * s.price)                     AS revenue,
       SUM(COALESCE(c.cogs, 0))                 AS cogs,
       SUM(COALESCE(e.expenses, 0))             AS expenses,
       SUM(s.qty * s.price)
         - SUM(COALESCE(c.cogs, 0))
         - SUM(COALESCE(e.expenses, 0))         AS profit,
       ROUND(100.0 * (SUM(s.qty * s.price)
         - SUM(COALESCE(c.cogs, 0))
         - SUM(COALESCE(e.expenses, 0)))
         / NULLIF(SUM(s.qty * s.price), 0), 2)  AS margin_pct
FROM sold s
JOIN products p ON p.id = s.product_id
LEFT JOIN cost c ON c.sale_id = s.id
LEFT JOIN spend e ON e.sale_id = s.id
WHERE (:date_from IS NULL OR s.date >= :date_from)
  AND (:date_to IS NULL OR s.date <= :date_to)
GROUP BY p.name, s.marketplace
ORDER BY profit DESC;
