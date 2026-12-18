"""Два способа защиты конкурентного создания заказов."""
import os

from sqlalchemy import select, update
from models import User, Product, Order


class OutOfStockError(Exception):
    pass


class InsufficientFundsError(Exception):
    pass


def create_order_locked(session, user_id, product_id):
    """Блокируем строки до проверки и завершения транзакции."""
    with session.begin():
        user = session.scalar(
            select(User).where(User.id == user_id).with_for_update()
        )
        if user is None:
            raise LookupError("Пользователь не найден")

        product = session.scalar(
            select(Product).where(Product.id == product_id).with_for_update()
        )
        if product is None:
            raise LookupError("Товар не найден")

        price = product.price
        if product.stock <= 0:
            raise OutOfStockError("Товара нет в наличии")
        if user.balance < price:
            raise InsufficientFundsError("Недостаточно средств")

        user.balance -= price
        product.stock -= 1
        session.add(Order(user_id=user_id, product_id=product_id, amount=price))


def create_order_conditional(session, user_id, product_id):
    """Проверяем и изменяем баланс и остаток условными UPDATE."""
    with session.begin():
        if session.scalar(select(User.id).where(User.id == user_id)) is None:
            raise LookupError("Пользователь не найден")

        price = session.scalar(select(Product.price).where(Product.id == product_id))
        if price is None:
            raise LookupError("Товар не найден")

        debit = session.execute(
            update(User)
            .where(User.id == user_id, User.balance >= price)
            .values(balance=User.balance - price)
        )
        if debit.rowcount != 1:
            raise InsufficientFundsError("Недостаточно средств")

        sale = session.execute(
            update(Product)
            .where(Product.id == product_id, Product.stock > 0)
            .values(stock=Product.stock - 1)
        )
        if sale.rowcount != 1:
            # Исключение откатит также предыдущее списание денег.
            raise OutOfStockError("Товара нет в наличии")

        session.add(Order(user_id=user_id, product_id=product_id, amount=price))


def create_order(session, user_id, product_id):
    """Выбираем механизм, не меняя исходные стенды."""
    strategy = os.getenv("ORDER_STRATEGY", "locked")
    if strategy == "locked":
        return create_order_locked(session, user_id, product_id)
    if strategy == "conditional":
        return create_order_conditional(session, user_id, product_id)
    raise ValueError(f"Неизвестный ORDER_STRATEGY: {strategy}")
