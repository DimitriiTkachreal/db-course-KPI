-- Запити для дослідження індексів. Кожен запит виконується з EXPLAIN (ANALYZE, BUFFERS)
-- до і після створення індексів зі скрипту 01_indexes.sql.

-- Q1. Замовлення за тиждень, сортування за датою (фільтр за діапазоном + сортування).
EXPLAIN (ANALYZE, BUFFERS)
SELECT "OrderID", "UserID", "OrderDate", "DeliveryAddress"
FROM "Orders"
WHERE "OrderDate" BETWEEN '2025-03-01' AND '2025-03-07'
ORDER BY "OrderDate";

-- Q2. Кількість замовлень і виторг за місяцями кварталу (фільтр + з'єднання + групування).
EXPLAIN (ANALYZE, BUFFERS)
SELECT date_trunc('month', o."OrderDate")::date AS "Month",
       COUNT(DISTINCT o."OrderID")               AS "OrdersCount",
       SUM(oi."Quantity" * i."Cost")             AS "Revenue"
FROM "Orders" o
JOIN "OrderItem" oi ON oi."OrderID" = o."OrderID"
JOIN "Items" i      ON i."ArticleID" = oi."ArticleID"
WHERE o."OrderDate" BETWEEN '2025-01-01' AND '2025-03-31'
GROUP BY 1
ORDER BY 1;

-- Q3. Історія замовлень користувача із сумою кожного замовлення (рівність + агрегування).
EXPLAIN (ANALYZE, BUFFERS)
SELECT o."OrderID", o."OrderDate",
       COUNT(oi."ArticleID")                     AS "Lines",
       COALESCE(SUM(oi."Quantity" * i."Cost"), 0) AS "Total"
FROM "Orders" o
LEFT JOIN "OrderItem" oi ON oi."OrderID" = o."OrderID"
LEFT JOIN "Items" i      ON i."ArticleID" = oi."ArticleID"
WHERE o."UserID" = 18504
GROUP BY o."OrderID", o."OrderDate"
ORDER BY o."OrderDate" DESC;

-- Q4. Десять останніх замовлень (сортування + LIMIT).
EXPLAIN (ANALYZE, BUFFERS)
SELECT "OrderID", "UserID", "OrderDate"
FROM "Orders"
ORDER BY "OrderDate" DESC
LIMIT 10;

-- Q5. Кількість замовлень за містами з 2021 року (умова охоплює ~85 % рядків).
EXPLAIN (ANALYZE, BUFFERS)
SELECT split_part("DeliveryAddress", ',', 1) AS "City", COUNT(*) AS "OrdersCount"
FROM "Orders"
WHERE "OrderDate" >= '2021-01-01'
GROUP BY 1
ORDER BY 2 DESC;

-- Q6. Користувачі, зареєстровані за тиждень (стовпець без фізичної кореляції з порядком рядків).
EXPLAIN (ANALYZE, BUFFERS)
SELECT "UserID", "FullName", "CreationDate"
FROM "Users"
WHERE "CreationDate" BETWEEN '2025-03-01' AND '2025-03-07'
ORDER BY "CreationDate";
