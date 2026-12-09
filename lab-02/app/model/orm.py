"""ORM-класи SQLAlchemy для таблиць БД з ЛР1. Імена атрибутів збігаються з іменами стовпців."""

from datetime import date

from sqlalchemy import Date, ForeignKeyConstraint, Integer, PrimaryKeyConstraint, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "Users"
    __table_args__ = (
        PrimaryKeyConstraint("UserID", name="Users_pkey"),
        UniqueConstraint("Email", name="Users_Email_key"),
    )

    UserID: Mapped[int] = mapped_column(Integer, autoincrement=False)
    Email: Mapped[str] = mapped_column(Text)
    FullName: Mapped[str] = mapped_column(Text)
    Password: Mapped[str] = mapped_column(Text)
    CreationDate: Mapped[date] = mapped_column(Date)

    # 1:M Users -> Orders. Вилучення батьківського запису перевіряє PostgreSQL (FK NO ACTION).
    orders: Mapped[list["Order"]] = relationship(back_populates="user", passive_deletes="all")


class Item(Base):
    __tablename__ = "Items"
    __table_args__ = (PrimaryKeyConstraint("ArticleID", name="Items_pkey"),)

    ArticleID: Mapped[int] = mapped_column(Integer, autoincrement=False)
    ItemName: Mapped[str] = mapped_column(Text)
    Quantity: Mapped[int] = mapped_column(Integer)
    Cost: Mapped[int] = mapped_column(Integer)

    lines: Mapped[list["OrderItem"]] = relationship(back_populates="item", passive_deletes="all")
    orders: Mapped[list["Order"]] = relationship(secondary="OrderItem", back_populates="items", viewonly=True)


class Order(Base):
    __tablename__ = "Orders"
    __table_args__ = (
        PrimaryKeyConstraint("OrderID", name="Orders_pkey"),
        ForeignKeyConstraint(["UserID"], ["Users.UserID"], name="Orders_UserID_fkey"),
    )

    OrderID: Mapped[int] = mapped_column(Integer, autoincrement=False)
    UserID: Mapped[int] = mapped_column(Integer)
    OrderDate: Mapped[date] = mapped_column(Date)
    DeliveryAddress: Mapped[str] = mapped_column(Text)

    user: Mapped[User] = relationship(back_populates="orders")
    # 1:M Orders -> OrderItem. Рядки замовлення при вилученні обробляє тригер БД, не ORM.
    lines: Mapped[list["OrderItem"]] = relationship(back_populates="order", passive_deletes="all")
    # M:M Orders <-> Items через OrderItem, лише для читання.
    items: Mapped[list[Item]] = relationship(secondary="OrderItem", back_populates="orders", viewonly=True)


class OrderItem(Base):
    __tablename__ = "OrderItem"
    __table_args__ = (
        PrimaryKeyConstraint("OrderID", "ArticleID", name="OrderItem_pkey"),
        ForeignKeyConstraint(["OrderID"], ["Orders.OrderID"], name="OrderItem_OrderID_fkey"),
        ForeignKeyConstraint(["ArticleID"], ["Items.ArticleID"], name="OrderItem_ArticleID_fkey"),
    )

    OrderID: Mapped[int] = mapped_column(Integer, autoincrement=False)
    ArticleID: Mapped[int] = mapped_column(Integer, autoincrement=False)
    Quantity: Mapped[int] = mapped_column(Integer)

    order: Mapped[Order] = relationship(back_populates="lines")
    item: Mapped[Item] = relationship(back_populates="lines")
