from datetime import datetime, timedelta
from peewee import ForeignKeyField, CharField, DateField, IntegerField
from app.models.user import BaseModel
from app.models.product import Product


class Batch(BaseModel):
    product = ForeignKeyField(Product, backref="batches", on_delete="CASCADE")
    batch_code = CharField(max_length=50)
    expiration_date = DateField()
    initial_amount = IntegerField()
    current_amount = IntegerField()

    @classmethod
    def add_batch(cls, product, batch_code, expiration_date, amount):
        """Registra um novo lote ou soma a quantidade se o mesmo lote/validade já existir."""
        code_clean = batch_code.strip().upper()

        existing_batch = cls.get_or_none(
            (cls.product == product) &
            (cls.batch_code == code_clean) &
            (cls.expiration_date == expiration_date)
        )

        if existing_batch:
            existing_batch.initial_amount += amount
            existing_batch.current_amount += amount
            existing_batch.save()
            return existing_batch

        return cls.create(
            product=product,
            batch_code=code_clean,
            expiration_date=expiration_date,
            initial_amount=amount,
            current_amount=amount
        )

    @classmethod
    def deduct_fefo(cls, product, amount_to_deduct):
        """Dá baixa automática nos lotes que vencem primeiro (FEFO)."""
        batches = (
            cls.select()
            .where((cls.product == product) & (cls.current_amount > 0))
            .order_by(cls.expiration_date.asc())
        )

        remaining = amount_to_deduct
        for batch in batches:
            if remaining <= 0:
                break
            if batch.current_amount >= remaining:
                batch.current_amount -= remaining
                batch.save()
                remaining = 0
            else:
                remaining -= batch.current_amount
                batch.current_amount = 0
                batch.save()

        return remaining == 0

    @classmethod
    def get_expiring_batches(cls, days=30):
        """Retorna lotes vencidos ou que vencem nos próximos X dias."""
        limit_date = (datetime.now() + timedelta(days=days)).date()
        return (
            cls.select(cls, Product)
            .join(Product)
            .where((cls.current_amount > 0) & (cls.expiration_date <= limit_date))
            .order_by(cls.expiration_date.asc())
        )
