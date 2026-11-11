"""Fresh prompts for the real-provider acceptance runs.

They deliberately cover the three acceptance requirements:
  * restaurant: overlapping resource names (order / order_item) and an explicit
    legitimate "completed" status choice,
  * expense: a required DateField plus a required DateTimeField,
  * library: four entities, so request-to-plan coverage is exercised.
"""

PROMPTS = {
    "restaurant": (
        "Build a Django REST API and React frontend for a restaurant. Menu items "
        "belong to categories. Customers place orders, and each order contains "
        "order items with a quantity and a unit price. An order's status is one "
        "of pending, preparing, ready, completed or cancelled."
    ),
    "expense": (
        "Build a Django REST API and React frontend to track expenses. Each "
        "expense has a description, a decimal amount, the date it was spent and "
        "the exact timestamp when it was recorded. Expenses also belong to a "
        "category and are paid with a payment method."
    ),
    "library": (
        "Build a Django REST API and React frontend for a library. Books are "
        "written by authors, members borrow books through loans, and every loan "
        "records its due date and the date it was returned."
    ),
}
