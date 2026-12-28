-- Unmapped items stay visible, so totals always match the source file.
CREATE OR ALTER VIEW trk.v_supplier_share AS
WITH supplier AS (
    SELECT s.week_start,
           ISNULL(m.category, N'Unmapped') AS category,
           ISNULL(m.supplier, N'Unmapped') AS supplier,
           SUM(s.value) AS value
    FROM trk.sales s JOIN map.item m ON m.item_code = s.item_code
    GROUP BY s.week_start, ISNULL(m.category, N'Unmapped'), ISNULL(m.supplier, N'Unmapped')
)
SELECT *, CAST(value / NULLIF(SUM(value) OVER (PARTITION BY week_start, category), 0)
               AS decimal(9,4)) AS share
FROM supplier;
GO
-- What to map first: the largest sales on top.
CREATE OR ALTER VIEW map.v_unmapped AS
SELECT m.item_code, m.added_at, SUM(s.value) AS value
FROM map.item m LEFT JOIN trk.sales s ON s.item_code = m.item_code
WHERE m.supplier IS NULL OR m.category IS NULL
GROUP BY m.item_code, m.added_at;
GO
