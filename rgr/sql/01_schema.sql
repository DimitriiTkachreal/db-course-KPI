-- Схема БД з лабораторної роботи №1 (lab-01/sql/scheme), предметна галузь: онлайн-магазин електроніки.
-- Зовнішні ключі без явної referential action, тобто ON DELETE / ON UPDATE NO ACTION.

CREATE TABLE public."Users" (
    "UserID"       integer NOT NULL,
    "Email"        text    NOT NULL,
    "FullName"     text    NOT NULL,
    "Password"     text    NOT NULL,
    "CreationDate" date    NOT NULL,
    CONSTRAINT "Users_pkey" PRIMARY KEY ("UserID"),
    CONSTRAINT "Users_Email_key" UNIQUE ("Email")
);

CREATE TABLE public."Orders" (
    "OrderID"         integer NOT NULL,
    "UserID"          integer NOT NULL,
    "OrderDate"       date    NOT NULL,
    "DeliveryAddress" text    NOT NULL,
    CONSTRAINT "Orders_pkey" PRIMARY KEY ("OrderID"),
    CONSTRAINT "Orders_UserID_fkey" FOREIGN KEY ("UserID") REFERENCES public."Users"("UserID")
);

CREATE TABLE public."Items" (
    "ArticleID" integer NOT NULL,
    "ItemName"  text    NOT NULL,
    "Quantity"  integer NOT NULL,
    "Cost"      integer NOT NULL,
    CONSTRAINT "Items_pkey" PRIMARY KEY ("ArticleID")
);

CREATE TABLE public."OrderItem" (
    "OrderID"   integer NOT NULL,
    "ArticleID" integer NOT NULL,
    "Quantity"  integer NOT NULL,
    CONSTRAINT "OrderItem_pkey" PRIMARY KEY ("OrderID", "ArticleID"),
    CONSTRAINT "OrderItem_OrderID_fkey" FOREIGN KEY ("OrderID") REFERENCES public."Orders"("OrderID"),
    CONSTRAINT "OrderItem_ArticleID_fkey" FOREIGN KEY ("ArticleID") REFERENCES public."Items"("ArticleID")
);
