-- Пошукові запити. У застосунку параметри %(name)s передаються засобами Psycopg;
-- для перевірки в pgAdmin 4 підставлено приклади значень.

-- Запит 1. Замовлення за період і шаблоном Email користувача
-- Параметри: date_from (date), date_to (date), email (text)
SELECT o."OrderID", u."FullName", u."Email", o."OrderDate", o."DeliveryAddress"
FROM "Orders" o
JOIN "Users" u ON u."UserID" = o."UserID"
WHERE o."OrderDate" BETWEEN '2025-01-01' AND '2025-01-31'
  AND u."Email" LIKE '%@kpi.ua'
ORDER BY o."OrderDate", o."OrderID";

-- Запит 2. Продажі товарів за ціною, назвою і наявністю на складі
-- Параметри: cost_from (int), cost_to (int), name (text), in_stock (bool)
SELECT i."ArticleID", i."ItemName", i."Cost", i."Quantity" AS "InStock",
       COUNT(oi."OrderID")  AS "OrdersCount",
       SUM(oi."Quantity")   AS "SoldQty",
       SUM(oi."Quantity" * i."Cost") AS "Revenue"
FROM "Items" i
JOIN "OrderItem" oi ON oi."ArticleID" = i."ArticleID"
WHERE i."Cost" BETWEEN 10000 AND 20000
  AND i."ItemName" LIKE 'Ноутбук%'
  AND (i."Quantity" > 0) = true
GROUP BY i."ArticleID", i."ItemName", i."Cost", i."Quantity"
ORDER BY "Revenue" DESC;

-- Запит 3. Сума покупок користувачів за датою реєстрації та містом доставки
-- Параметри: reg_from (date), reg_to (date), address (text), min_total (int)
SELECT u."UserID", u."FullName", u."CreationDate",
       COUNT(DISTINCT o."OrderID")       AS "OrdersCount",
       SUM(oi."Quantity" * i."Cost")     AS "Total"
FROM "Users" u
JOIN "Orders" o     ON o."UserID" = u."UserID"
JOIN "OrderItem" oi ON oi."OrderID" = o."OrderID"
JOIN "Items" i      ON i."ArticleID" = oi."ArticleID"
WHERE u."CreationDate" BETWEEN '2015-01-01' AND '2016-12-31'
  AND o."DeliveryAddress" LIKE 'м. Київ%'
GROUP BY u."UserID", u."FullName", u."CreationDate"
HAVING SUM(oi."Quantity" * i."Cost") >= 500000
ORDER BY "Total" DESC;
