"""SQL-тексти генерації даних і пошукових запитів. Значення від користувача передаються лише параметрами %(name)s."""

# ---------- Генерація псевдовипадкових даних (параметр n — кількість записів) ----------

GENERATE = {
    "Users": """
INSERT INTO "Users" ("UserID", "Email", "FullName", "Password", "CreationDate")
SELECT s.m + g,
       'user' || (s.m + g) || '@' ||
           (ARRAY['gmail.com', 'ukr.net', 'i.ua', 'kpi.ua'])[1 + floor(random() * 4)::int],
       (ARRAY['Ткач', 'Коваленко', 'Бондаренко', 'Шевченко', 'Мельник', 'Кравченко', 'Олійник', 'Поліщук'])
           [1 + floor(random() * 8)::int] || ' ' ||
       (ARRAY['Дмитро Іванович', 'Олена Петрівна', 'Андрій Сергійович', 'Ірина Олегівна',
              'Максим Андрійович', 'Анна Миколаївна', 'Олег Петрович', 'Марія Іванівна'])
           [1 + floor(random() * 8)::int],
       md5(random()::text),
       DATE '2015-01-01' + floor(random() * (CURRENT_DATE - DATE '2015-01-01' + 1))::int
FROM generate_series(1, %(n)s) AS g,
     (SELECT COALESCE(MAX("UserID"), 0) AS m FROM "Users") AS s
""",
    "Items": """
INSERT INTO "Items" ("ArticleID", "ItemName", "Quantity", "Cost")
SELECT s.m + g,
       (ARRAY['Смартфон', 'Ноутбук', 'Планшет', 'Монітор', 'Навушники', 'Клавіатура', 'Миша', 'Роутер'])
           [1 + floor(random() * 8)::int] || ' ' ||
       chr(65 + floor(random() * 26)::int) || chr(65 + floor(random() * 26)::int) || '-' ||
           (100 + floor(random() * 900)::int),
       floor(random() * 501)::int,
       100 + floor(random() * 99901)::int
FROM generate_series(1, %(n)s) AS g,
     (SELECT COALESCE(MAX("ArticleID"), 0) AS m FROM "Items") AS s
""",
    "Orders": """
INSERT INTO "Orders" ("OrderID", "UserID", "OrderDate", "DeliveryAddress")
SELECT s.m + g,
       u.ids[1 + floor(random() * cardinality(u.ids))::int],
       DATE '2020-01-01' + floor(random() * (CURRENT_DATE - DATE '2020-01-01' + 1))::int,
       'м. ' || (ARRAY['Київ', 'Львів', 'Одеса', 'Харків', 'Дніпро', 'Вінниця'])[1 + floor(random() * 6)::int] ||
       ', вул. ' || (ARRAY['Шевченка', 'Франка', 'Грушевського', 'Січових Стрільців', 'Хрещатик'])
           [1 + floor(random() * 5)::int] ||
       ', ' || (1 + floor(random() * 150)::int)
FROM generate_series(1, %(n)s) AS g,
     (SELECT array_agg("UserID") AS ids FROM "Users") AS u,
     (SELECT COALESCE(MAX("OrderID"), 0) AS m FROM "Orders") AS s
""",
    "OrderItem": """
INSERT INTO "OrderItem" ("OrderID", "ArticleID", "Quantity")
SELECT c.oid, c.aid, 1 + floor(random() * 5)::int
FROM (SELECT o.ids[1 + floor(random() * cardinality(o.ids))::int] AS oid,
             i.ids[1 + floor(random() * cardinality(i.ids))::int] AS aid
      FROM generate_series(1, %(n)s * 2) AS g,
           (SELECT array_agg("OrderID") AS ids FROM "Orders") AS o,
           (SELECT array_agg("ArticleID") AS ids FROM "Items") AS i
      EXCEPT
      SELECT "OrderID", "ArticleID" FROM "OrderItem") AS c
LIMIT %(n)s
""",
}

# Таблиці, які мають бути непорожніми перед генерацією (джерела значень зовнішніх ключів).
GENERATE_DEPENDS = {
    "Users": [],
    "Items": [],
    "Orders": ["Users"],
    "OrderItem": ["Orders", "Items"],
}

# ---------- Пошукові запити ----------

SEARCH = {
    1: {
        "title": "Замовлення за період і шаблоном Email користувача",
        "params": [
            ("date_from", "date", "Дата замовлення від (YYYY-MM-DD)"),
            ("date_to", "date", "Дата замовлення до (YYYY-MM-DD)"),
            ("email", "text", "Шаблон Email для LIKE (напр. %@kpi.ua)"),
        ],
        "sql": """
SELECT o."OrderID", u."FullName", u."Email", o."OrderDate", o."DeliveryAddress"
FROM "Orders" o
JOIN "Users" u ON u."UserID" = o."UserID"
WHERE o."OrderDate" BETWEEN %(date_from)s AND %(date_to)s
  AND u."Email" LIKE %(email)s
ORDER BY o."OrderDate", o."OrderID"
""",
    },
    2: {
        "title": "Продажі товарів за ціною, назвою і наявністю на складі",
        "params": [
            ("cost_from", "int", "Ціна від"),
            ("cost_to", "int", "Ціна до"),
            ("name", "text", "Шаблон назви для LIKE (напр. Ноутбук%)"),
            ("in_stock", "bool", "Товар у наявності (true/false)"),
        ],
        "sql": """
SELECT i."ArticleID", i."ItemName", i."Cost", i."Quantity" AS "InStock",
       COUNT(oi."OrderID")  AS "OrdersCount",
       SUM(oi."Quantity")   AS "SoldQty",
       SUM(oi."Quantity" * i."Cost") AS "Revenue"
FROM "Items" i
JOIN "OrderItem" oi ON oi."ArticleID" = i."ArticleID"
WHERE i."Cost" BETWEEN %(cost_from)s AND %(cost_to)s
  AND i."ItemName" LIKE %(name)s
  AND (i."Quantity" > 0) = %(in_stock)s
GROUP BY i."ArticleID", i."ItemName", i."Cost", i."Quantity"
ORDER BY "Revenue" DESC
""",
    },
    3: {
        "title": "Сума покупок користувачів за датою реєстрації та містом доставки",
        "params": [
            ("reg_from", "date", "Дата реєстрації від (YYYY-MM-DD)"),
            ("reg_to", "date", "Дата реєстрації до (YYYY-MM-DD)"),
            ("address", "text", "Шаблон адреси для LIKE (напр. м. Київ%)"),
            ("min_total", "int", "Мінімальна сума покупок (HAVING)"),
        ],
        "sql": """
SELECT u."UserID", u."FullName", u."CreationDate",
       COUNT(DISTINCT o."OrderID")       AS "OrdersCount",
       SUM(oi."Quantity" * i."Cost")     AS "Total"
FROM "Users" u
JOIN "Orders" o     ON o."UserID" = u."UserID"
JOIN "OrderItem" oi ON oi."OrderID" = o."OrderID"
JOIN "Items" i      ON i."ArticleID" = oi."ArticleID"
WHERE u."CreationDate" BETWEEN %(reg_from)s AND %(reg_to)s
  AND o."DeliveryAddress" LIKE %(address)s
GROUP BY u."UserID", u."FullName", u."CreationDate"
HAVING SUM(oi."Quantity" * i."Cost") >= %(min_total)s
ORDER BY "Total" DESC
""",
    },
}
