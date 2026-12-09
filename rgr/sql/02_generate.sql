-- Генерація псевдовипадкових даних. У застосунку кількість записів передається параметром %(n)s;
-- для перевірки в pgAdmin 4 підставлено 100000. Порядок виконання: Users, Items, Orders, OrderItem.

-- Users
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
FROM generate_series(1, 100000) AS g,
     (SELECT COALESCE(MAX("UserID"), 0) AS m FROM "Users") AS s;

-- Items
INSERT INTO "Items" ("ArticleID", "ItemName", "Quantity", "Cost")
SELECT s.m + g,
       (ARRAY['Смартфон', 'Ноутбук', 'Планшет', 'Монітор', 'Навушники', 'Клавіатура', 'Миша', 'Роутер'])
           [1 + floor(random() * 8)::int] || ' ' ||
       chr(65 + floor(random() * 26)::int) || chr(65 + floor(random() * 26)::int) || '-' ||
           (100 + floor(random() * 900)::int),
       floor(random() * 501)::int,
       100 + floor(random() * 99901)::int
FROM generate_series(1, 100000) AS g,
     (SELECT COALESCE(MAX("ArticleID"), 0) AS m FROM "Items") AS s;

-- Orders
INSERT INTO "Orders" ("OrderID", "UserID", "OrderDate", "DeliveryAddress")
SELECT s.m + g,
       u.ids[1 + floor(random() * cardinality(u.ids))::int],
       DATE '2020-01-01' + floor(random() * (CURRENT_DATE - DATE '2020-01-01' + 1))::int,
       'м. ' || (ARRAY['Київ', 'Львів', 'Одеса', 'Харків', 'Дніпро', 'Вінниця'])[1 + floor(random() * 6)::int] ||
       ', вул. ' || (ARRAY['Шевченка', 'Франка', 'Грушевського', 'Січових Стрільців', 'Хрещатик'])
           [1 + floor(random() * 5)::int] ||
       ', ' || (1 + floor(random() * 150)::int)
FROM generate_series(1, 100000) AS g,
     (SELECT array_agg("UserID") AS ids FROM "Users") AS u,
     (SELECT COALESCE(MAX("OrderID"), 0) AS m FROM "Orders") AS s;

-- OrderItem
INSERT INTO "OrderItem" ("OrderID", "ArticleID", "Quantity")
SELECT c.oid, c.aid, 1 + floor(random() * 5)::int
FROM (SELECT o.ids[1 + floor(random() * cardinality(o.ids))::int] AS oid,
             i.ids[1 + floor(random() * cardinality(i.ids))::int] AS aid
      FROM generate_series(1, 100000 * 2) AS g,
           (SELECT array_agg("OrderID") AS ids FROM "Orders") AS o,
           (SELECT array_agg("ArticleID") AS ids FROM "Items") AS i
      EXCEPT
      SELECT "OrderID", "ArticleID" FROM "OrderItem") AS c
LIMIT 100000;
