from typing import Final

from simulator.scenario.catalog import at
from simulator.scenario.model import SupplierEmail

SUPPLIER_EMAILS: Final = (
    SupplierEmail(
        "email-001",
        "anna@roofform.example",
        "Your order PO-1006-1",
        at(16, "09:10"),
        """Hello,

Thank you for your order (your reference PO-1006-1). Unfortunately we are delayed at the factory,
so the 400 roof tiles will reach your store on Friday 20 November in the morning.

We apologise for the delay.

Best regards,
Anna, Roofform Ltd
""",
    ),
    SupplierEmail(
        "email-002",
        "sales@nordicwindow.example",
        "Your order PO-1007-1",
        at(16, "10:30"),
        """Hello,

Regarding your order PO-1007-1 (4 windows 120x120): production is running
behind. We expect to ship early next week and will confirm the exact date
as soon as we can.

Best regards,
Nordic Window Supply
""",
    ),
)
