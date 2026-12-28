-- Unmapped items stay visible, so totals always match the source file.
CREATE OR ALTER VIEW trk.v_brand_share AS
WITH brand AS (
    SELECT s.week_start,
           ISNULL(m.category, N'Не розподілено') AS category,
           ISNULL(m.brand, N'Не розподілено') AS brand,
           SUM(s.value) AS value
    FROM trk.sales s JOIN map.item m ON m.item_code = s.item_code
    GROUP BY s.week_start, ISNULL(m.category, N'Не розподілено'), ISNULL(m.brand, N'Не розподілено')
)
SELECT *, CAST(value / NULLIF(SUM(value) OVER (PARTITION BY week_start, category), 0)
               AS decimal(9,4)) AS share
FROM brand;
GO
-- What to map first: the largest sales on top.
CREATE OR ALTER VIEW map.v_unmapped AS
SELECT m.item_code, m.added_at, SUM(s.value) AS value
FROM map.item m LEFT JOIN trk.sales s ON s.item_code = m.item_code
WHERE m.brand IS NULL OR m.category IS NULL
GROUP BY m.item_code, m.added_at;
GO
