"""Shared schema field types — the row/money vocabulary used everywhere.

One place for the field constraints every schema repeats: a user-facing
row label (1-100 chars) and a money amount (Decimal, unconstrained —
amounts may be negative for refunds/adjustments).
"""

from decimal import Decimal
from typing import Annotated

from pydantic import Field

# Label of an income/expense row or category (user data, never translated).
RowLabel = Annotated[str, Field(min_length=1, max_length=100)]

# A money amount. Deliberately unconstrained: refunds, rebates, and
# adjustments may be negative.
MoneyAmount = Annotated[Decimal, Field()]

# A strictly positive money amount — for quantities where a sign makes
# no sense (savings goal targets).
PositiveAmount = Annotated[Decimal, Field(gt=0)]
