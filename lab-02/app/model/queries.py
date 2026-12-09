"""SQL генерації даних і пошукові запити, побудовані засобами SQLAlchemy select()."""

from sqlalchemy import func, select

from app.model.orm import Item, Order, OrderItem, User

# ---------- Генерація псевдовипадкових даних ----------
# Генерація лишається пакетною SQL-операцією PostgreSQL і виконується через exec_driver_sql,
# тому параметр має формат драйвера psycopg: %(n)s.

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
    # Дата замовлення не раніше дати реєстрації користувача і не пізніше поточної дати:
    # цього вимагає тригер Orders_before_ins_del (sql/03_trigger.sql).
    "Orders": """
INSERT INTO "Orders" ("OrderID", "UserID", "OrderDate", "DeliveryAddress")
SELECT s.m + r.g,
       u."UserID",
       d.lo + floor(random() * (CURRENT_DATE - d.lo + 1))::int,
       'м. ' || (ARRAY['Київ', 'Львів', 'Одеса', 'Харків', 'Дніпро', 'Вінниця'])[1 + floor(random() * 6)::int] ||
       ', вул. ' || (ARRAY['Шевченка', 'Франка', 'Грушевського', 'Січових Стрільців', 'Хрещатик'])
           [1 + floor(random() * 5)::int] ||
       ', ' || (1 + floor(random() * 150)::int)
FROM (SELECT g, a.ids[1 + floor(random() * cardinality(a.ids))::int] AS uid
      FROM generate_series(1, %(n)s) AS g,
           (SELECT array_agg("UserID") AS ids FROM "Users") AS a) AS r
JOIN "Users" u ON u."UserID" = r.uid
CROSS JOIN LATERAL (SELECT GREATEST(u."CreationDate", DATE '2020-01-01') AS lo) AS d,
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

GENERATE_DEPENDS = {
    "Users": [],
    "Items": [],
    "Orders": ["Users"],
    "OrderItem": ["Orders", "Items"],
}

# ---------- Пошукові запити ----------


def orders_by_period_and_email(p):
    return (
        select(Order.OrderID, User.FullName, User.Email, Order.OrderDate, Order.DeliveryAddress)
        .join(Order.user)
        .where(Order.OrderDate.between(p["date_from"], p["date_to"]), User.Email.like(p["email"]))
        .order_by(Order.OrderDate, Order.OrderID)
    )


def item_sales(p):
    revenue = func.sum(OrderItem.Quantity * Item.Cost).label("Revenue")
    return (
        select(
            Item.ArticleID, Item.ItemName, Item.Cost, Item.Quantity.label("InStock"),
            func.count(OrderItem.OrderID).label("OrdersCount"),
            func.sum(OrderItem.Quantity).label("SoldQty"),
            revenue,
        )
        .join(Item.lines)
        .where(
            Item.Cost.between(p["cost_from"], p["cost_to"]),
            Item.ItemName.like(p["name"]),
            (Item.Quantity > 0) == p["in_stock"],
        )
        .group_by(Item.ArticleID, Item.ItemName, Item.Cost, Item.Quantity)
        .order_by(revenue.desc())
    )


def user_totals(p):
    total = func.sum(OrderItem.Quantity * Item.Cost)
    return (
        select(
            User.UserID, User.FullName, User.CreationDate,
            func.count(Order.OrderID.distinct()).label("OrdersCount"),
            total.label("Total"),
        )
        .join(User.orders)
        .join(Order.lines)
        .join(OrderItem.item)
        .where(
            User.CreationDate.between(p["reg_from"], p["reg_to"]),
            Order.DeliveryAddress.like(p["address"]),
        )
        .group_by(User.UserID, User.FullName, User.CreationDate)
        .having(total >= p["min_total"])
        .order_by(total.desc())
    )


SEARCH = {
    1: {
        "title": "Замовлення за період і шаблоном Email користувача",
        "params": [
            ("date_from", "date", "Дата замовлення від (YYYY-MM-DD)"),
            ("date_to", "date", "Дата замовлення до (YYYY-MM-DD)"),
            ("email", "text", "Шаблон Email для LIKE (напр. %@kpi.ua)"),
        ],
        "stmt": orders_by_period_and_email,
    },
    2: {
        "title": "Продажі товарів за ціною, назвою і наявністю на складі",
        "params": [
            ("cost_from", "int", "Ціна від"),
            ("cost_to", "int", "Ціна до"),
            ("name", "text", "Шаблон назви для LIKE (напр. Ноутбук%)"),
            ("in_stock", "bool", "Товар у наявності (true/false)"),
        ],
        "stmt": item_sales,
    },
    3: {
        "title": "Сума покупок користувачів за датою реєстрації та містом доставки",
        "params": [
            ("reg_from", "date", "Дата реєстрації від (YYYY-MM-DD)"),
            ("reg_to", "date", "Дата реєстрації до (YYYY-MM-DD)"),
            ("address", "text", "Шаблон адреси для LIKE (напр. м. Київ%)"),
            ("min_total", "int", "Мінімальна сума покупок (HAVING)"),
        ],
        "stmt": user_totals,
    },
}
