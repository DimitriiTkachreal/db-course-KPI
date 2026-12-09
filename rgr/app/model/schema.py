"""Опис таблиць БД з ЛР1: стовпці, типи, первинні ключі, зовнішні ключі."""

# Тип стовпця визначає перетворення введеного рядка в controller: int, date, text.
TABLES = {
    "Users": {
        "pk": ["UserID"],
        "columns": [("UserID", "int"), ("Email", "text"), ("FullName", "text"),
                    ("Password", "text"), ("CreationDate", "date")],
    },
    "Items": {
        "pk": ["ArticleID"],
        "columns": [("ArticleID", "int"), ("ItemName", "text"), ("Quantity", "int"), ("Cost", "int")],
    },
    "Orders": {
        "pk": ["OrderID"],
        "columns": [("OrderID", "int"), ("UserID", "int"), ("OrderDate", "date"),
                    ("DeliveryAddress", "text")],
    },
    "OrderItem": {
        "pk": ["OrderID", "ArticleID"],
        "columns": [("OrderID", "int"), ("ArticleID", "int"), ("Quantity", "int")],
    },
}

# Зовнішні ключі: ім'я обмеження -> (дочірня таблиця, стовпець, батьківська таблиця).
# Усі FK у схемі ЛР1 мають дію NO ACTION.
FOREIGN_KEYS = {
    "Orders_UserID_fkey": ("Orders", "UserID", "Users"),
    "OrderItem_OrderID_fkey": ("OrderItem", "OrderID", "Orders"),
    "OrderItem_ArticleID_fkey": ("OrderItem", "ArticleID", "Items"),
}

UNIQUE_KEYS = {
    "Users_Email_key": "Користувач з таким Email уже існує.",
    "Users_pkey": "Користувач з таким UserID уже існує.",
    "Items_pkey": "Товар з таким ArticleID уже існує.",
    "Orders_pkey": "Замовлення з таким OrderID уже існує.",
    "OrderItem_pkey": "Цей товар уже є в цьому замовленні (OrderID, ArticleID).",
}
