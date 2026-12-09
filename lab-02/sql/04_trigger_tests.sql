-- Перевірка тригера orders_before_ins_del_trg. Виконувати по одному блоку.
-- Тестові замовлення мають OrderID 200001, 200002 і після сценаріїв 4, 5 вилучаються.

-- Початкові дані: користувач і два товари.
SELECT "UserID", "FullName", "CreationDate" FROM "Users" WHERE "UserID" = 18504;
SELECT "ArticleID", "ItemName", "Quantity" FROM "Items" WHERE "ArticleID" IN (1, 2) ORDER BY 1;

-- Сценарій 1. INSERT: дата не задана, адреса з зайвими пробілами і без "м. ".
INSERT INTO "Orders" ("OrderID", "UserID", "OrderDate", "DeliveryAddress")
VALUES (200001, 18504, NULL, '  Київ,   вул.  Хрещатик,   5 ');
SELECT * FROM "Orders" WHERE "OrderID" = 200001;

-- Сценарій 2. INSERT: дата в майбутньому та дата, раніша за реєстрацію користувача (2021-06-29).
INSERT INTO "Orders" VALUES (200002, 18504, CURRENT_DATE + 1, 'м. Львів, вул. Франка, 1');
INSERT INTO "Orders" VALUES (200002, 18504, '2021-01-15', 'м. Львів, вул. Франка, 1');

-- Сценарій 3. INSERT: неіснуючий користувач. SELECT INTO STRICT не знаходить рядок,
-- виняток no_data_found перехоплюється в блоці EXCEPTION і перетворюється на foreign_key_violation.
INSERT INTO "Orders" VALUES (200002, 999999, '2025-01-15', 'м. Львів, вул. Франка, 1');

-- Сценарій 4. DELETE замовлення, оформленого сьогодні.
-- Оформлення: два рядки OrderItem, товар списується зі складу.
INSERT INTO "OrderItem" VALUES (200001, 1, 3), (200001, 2, 2);
UPDATE "Items" i SET "Quantity" = i."Quantity" - oi."Quantity"
FROM "OrderItem" oi WHERE oi."OrderID" = 200001 AND oi."ArticleID" = i."ArticleID";
SELECT "ArticleID", "Quantity" FROM "Items" WHERE "ArticleID" IN (1, 2) ORDER BY 1;

DELETE FROM "Orders" WHERE "OrderID" = 200001;

SELECT "ArticleID", "Quantity" FROM "Items" WHERE "ArticleID" IN (1, 2) ORDER BY 1;
SELECT COUNT(*) AS "Lines" FROM "OrderItem" WHERE "OrderID" = 200001;

-- Сценарій 5. DELETE замовлення, старшого за 14 днів: рядки вилучаються, склад не змінюється.
INSERT INTO "Orders" VALUES (200002, 18504, '2024-05-10', 'м. Одеса, вул. Шевченка, 7');
INSERT INTO "OrderItem" VALUES (200002, 1, 4), (200002, 2, 1);
SELECT "ArticleID", "Quantity" FROM "Items" WHERE "ArticleID" IN (1, 2) ORDER BY 1;

DELETE FROM "Orders" WHERE "OrderID" = 200002;

SELECT "ArticleID", "Quantity" FROM "Items" WHERE "ArticleID" IN (1, 2) ORDER BY 1;
SELECT COUNT(*) AS "Lines" FROM "OrderItem" WHERE "OrderID" = 200002;
