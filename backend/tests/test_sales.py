import unittest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import Base
from app.routers.sales import get_sales


class GetSalesTests(unittest.TestCase):
    def test_sales_list_eager_loads_details_in_bounded_queries(self):
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(bind=engine)
        statement_count = 0

        def count_selects(connection, cursor, statement, parameters, context, executemany):
            nonlocal statement_count
            if statement.lstrip().upper().startswith("SELECT"):
                statement_count += 1

        event.listen(engine, "before_cursor_execute", count_selects)
        try:
            with Session(engine) as db:
                for index in range(3):
                    customer = models.Customer(name=f"Customer {index}")
                    sale = models.Sale(
                        invoice_number=f"INV-{index}",
                        customer=customer,
                        total_amount=100,
                        cgst=9,
                        sgst=9,
                        grand_total=118,
                    )
                    sale.items.append(
                        models.SaleItem(
                            description="Item",
                            quantity=1,
                            rate=100,
                            amount=118,
                        )
                    )
                    db.add(sale)
                db.commit()
                statement_count = 0

                sales = get_sales(db=db)
                response = [
                    schemas.SaleWithDetails.model_validate(sale)
                    for sale in sales
                ]

                self.assertEqual(len(response), 3)
                self.assertEqual(response[0].customer.name, "Customer 2")
                self.assertEqual(response[0].items[0].description, "Item")
                self.assertEqual(statement_count, 2)
        finally:
            event.remove(engine, "before_cursor_execute", count_selects)
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
