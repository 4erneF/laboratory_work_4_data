"""Проверка ограничений CHECK независимо от create_order."""
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from db import SessionLocal
from models import User, Product


def check(model, field, invalid):
    with SessionLocal() as session:
        before = getattr(session.get(model, 1), field)
        try:
            setattr(session.get(model, 1), field, invalid)
            session.commit()
        except IntegrityError as error:
            session.rollback()
            print(f"{field}: БД отклонила запись ({error.orig.diag.constraint_name})")
        else:
            raise AssertionError(f"Недопустимое значение {field} сохранено")

        after = getattr(session.get(model, 1), field)
        print(f"{field}: до={before}, после отката={after}")
        assert after == before


if __name__ == "__main__":
    check(User, "balance", Decimal("-1.00"))
    check(Product, "stock", -1)
