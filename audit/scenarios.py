"""Six new application scenarios for the audit, with expectations.

`plan` is the planner-shaped fixture used by the deterministic end-to-end runs.
It is a *test input*, not part of production code: the real-provider runs let
the actual planner infer its own domain, and `expectations` is what the audit
checks the output against.
"""

SCENARIOS = {
    "appointment": {
        "title": "Appointment Booking",
        "request": (
            "Create an appointment booking application with a Django REST API and a "
            "React frontend where customers book services with staff members at a "
            "specific start and end time, and every appointment has a status."
        ),
        "paraphrase": (
            "I need a booking system: a Django REST API plus a React interface. "
            "Clients reserve a service with a member of staff for a time window, and "
            "each booking tracks where it stands (scheduled, done or cancelled)."
        ),
        "plan": [
            {
                "name": "customer",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "email", "type": "str"},
                    {"name": "phone", "type": "str"},
                ],
            },
            {
                "name": "service",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "duration_minutes", "type": "int", "default": 30},
                    {"name": "price", "type": "decimal"},
                ],
            },
            {
                "name": "staff_member",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "email", "type": "str"},
                ],
            },
            {
                "name": "appointment",
                "fields": [
                    {"name": "customer", "type": "fk", "required": True, "related_to": "customer"},
                    {"name": "service", "type": "fk", "required": True, "related_to": "service"},
                    {
                        "name": "staff_member",
                        "type": "fk",
                        "required": True,
                        "related_to": "staff_member",
                    },
                    {"name": "starts_at", "type": "datetime", "required": True},
                    {"name": "ends_at", "type": "datetime", "required": True},
                    {
                        "name": "status",
                        "type": "str",
                        "choices": ["scheduled", "completed", "cancelled"],
                        "default": "scheduled",
                    },
                    {"name": "notes", "type": "text"},
                ],
            },
        ],
        "expected": {
            "resources": [
                {"name": "customer", "synonyms": ["client", "customer"]},
                {"name": "service", "synonyms": ["service"]},
                {"name": "staff_member", "synonyms": ["staff", "staff_member", "employee", "staffmember"]},
                {
                    "name": "appointment",
                    "synonyms": ["appointment", "booking"],
                    "fields": [
                        {"name": "starts_at", "synonyms": ["starts_at", "start_time", "start"]},
                        {"name": "ends_at", "synonyms": ["ends_at", "end_time", "end"]},
                        {"name": "status", "synonyms": ["status"]},
                    ],
                    "relations": [
                        {"field": ["customer", "client"], "target": "customer"},
                        {"field": ["service"], "target": "service"},
                        {"field": ["staff_member", "staff", "employee"], "target": "staff_member"},
                    ],
                },
            ]
        },
        "business_rules": [
            {
                "id": "appointment_time_order",
                "rule": "ends_at must be after starts_at",
                "classification": "reasonably implied",
            }
        ],
    },
    "expense": {
        "title": "Expense Management",
        "request": (
            "Create an expense management application with a Django REST API and a "
            "React frontend where expenses record an amount, the date they were spent, "
            "a category and the payment method used."
        ),
        "paraphrase": (
            "Build me a Django plus React tool to log spending. Every spend entry needs "
            "an exact monetary amount, when it happened, what kind of spend it was, and "
            "how it was paid for."
        ),
        "plan": [
            {
                "name": "category",
                "fields": [{"name": "name", "type": "str", "required": True}],
            },
            {
                "name": "payment_method",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "details", "type": "text"},
                ],
            },
            {
                "name": "expense",
                "fields": [
                    {"name": "description", "type": "str", "required": True},
                    {"name": "amount", "type": "decimal", "required": True},
                    {"name": "spent_on", "type": "date", "required": True},
                    {
                        "name": "category",
                        "type": "fk",
                        "required": True,
                        "related_to": "category",
                    },
                    {
                        "name": "payment_method",
                        "type": "fk",
                        "required": True,
                        "related_to": "payment_method",
                    },
                ],
            },
        ],
        "expected": {
            "resources": [
                {
                    "name": "category",
                    "synonyms": ["category", "spend_type", "type", "kind"],
                },
                {"name": "payment_method", "synonyms": ["payment_method", "paymentmethod", "payment"]},
                {
                    "name": "expense",
                    "synonyms": ["expense", "spending", "spend_entry", "entry", "spend"],
                    "fields": [
                        {"name": "amount", "synonyms": ["amount", "value", "total"]},
                        {
                            "name": "spent_on",
                            "synonyms": ["spent_on", "date", "spent_at", "expense_date", "occurred_at"],
                        },
                        {"name": "category", "synonyms": ["category", "spend_type", "type", "kind"]},
                        {"name": "payment_method", "synonyms": ["payment_method", "method", "payment"]},
                    ],
                    "relations": [
                        {"field": ["category", "spend_type", "type", "kind"], "target": "category"},
                        {"field": ["payment_method", "method", "payment"], "target": "payment_method"},
                    ],
                },
            ]
        },
        "business_rules": [
            {
                "id": "decimal_precision",
                "rule": "amount round-trips exactly as a decimal (no float drift)",
                "classification": "required",
            }
        ],
    },
    "library": {
        "title": "Library Management",
        "request": (
            "Create a library management application with a Django REST API and a "
            "React frontend where books have authors, members borrow books through "
            "loans, and every loan records its due date and return date."
        ),
        "paraphrase": (
            "Make a Django REST API and React app for a small library: titles written by "
            "one or more writers, people who can borrow them, and a lending record that "
            "says when it is due back and when it actually came back."
        ),
        "plan": [
            {
                "name": "author",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "bio", "type": "text"},
                ],
            },
            {
                "name": "book",
                "fields": [
                    {"name": "title", "type": "str", "required": True},
                    {"name": "isbn", "type": "str"},
                    {"name": "published_year", "type": "int"},
                    {"name": "authors", "type": "m2m", "related_to": "author"},
                ],
            },
            {
                "name": "member",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "email", "type": "str"},
                    {"name": "joined_on", "type": "date"},
                ],
            },
            {
                "name": "loan",
                "fields": [
                    {"name": "book", "type": "fk", "required": True, "related_to": "book"},
                    {"name": "member", "type": "fk", "required": True, "related_to": "member"},
                    {"name": "borrowed_at", "type": "datetime", "required": True},
                    {"name": "due_at", "type": "datetime", "required": True},
                    {"name": "returned_at", "type": "datetime"},
                ],
            },
        ],
        "expected": {
            "resources": [
                {"name": "author", "synonyms": ["author", "writer"]},
                {"name": "book", "synonyms": ["book", "title", "publication"]},
                {"name": "member", "synonyms": ["member", "borrower", "reader"]},
                {
                    "name": "loan",
                    "synonyms": ["loan", "borrowing", "lending"],
                    "fields": [
                        {"name": "due_at", "synonyms": ["due_at", "due_date", "due_on", "due"]},
                        {
                            "name": "returned_at",
                            "synonyms": ["returned_at", "return_date", "returned_on", "returned"],
                        },
                    ],
                    "relations": [
                        {"field": ["book"], "target": "book"},
                        {"field": ["member", "borrower"], "target": "member"},
                    ],
                },
            ],
            "m2m": [{"resource": "book", "target": "author"}],
        },
        "business_rules": [
            {
                "id": "returned_loan_state",
                "rule": "a returned loan is distinguishable from an active one",
                "classification": "reasonably implied",
            }
        ],
    },
    "project": {
        "title": "Project and Team Management",
        "request": (
            "Create a project and team management application with a Django REST API and "
            "a React frontend where projects contain tasks, team members receive task "
            "assignments, tasks have a priority and a due date, and projects have a status."
        ),
        "paraphrase": (
            "A Django/React workspace where a group of people organise work: each effort "
            "has a lifecycle state and contains to-dos with urgency and a deadline, and "
            "individuals are assigned those to-dos."
        ),
        "plan": [
            {
                "name": "project",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "description", "type": "text"},
                    {
                        "name": "status",
                        "type": "str",
                        "choices": ["planning", "active", "completed"],
                        "default": "planning",
                    },
                ],
            },
            {
                "name": "team_member",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "email", "type": "str"},
                    {"name": "role", "type": "str"},
                ],
            },
            {
                "name": "task",
                "fields": [
                    {"name": "project", "type": "fk", "required": True, "related_to": "project"},
                    {"name": "title", "type": "str", "required": True},
                    {
                        "name": "priority",
                        "type": "str",
                        "choices": ["low", "medium", "high"],
                        "default": "medium",
                    },
                    {"name": "due_date", "type": "date"},
                    {
                        "name": "status",
                        "type": "str",
                        "choices": ["todo", "in_progress", "done"],
                        "default": "todo",
                    },
                ],
            },
            {
                "name": "task_assignment",
                "fields": [
                    {"name": "task", "type": "fk", "required": True, "related_to": "task"},
                    {
                        "name": "team_member",
                        "type": "fk",
                        "required": True,
                        "related_to": "team_member",
                    },
                    {"name": "assigned_at", "type": "datetime"},
                ],
            },
        ],
        "expected": {
            "resources": [
                {"name": "project", "synonyms": ["project"]},
                {"name": "team_member", "synonyms": ["team_member", "member", "teammember", "person"]},
                {
                    "name": "task",
                    "synonyms": ["task", "todo_item"],
                    "fields": [
                        {"name": "priority", "synonyms": ["priority"]},
                        {"name": "due_date", "synonyms": ["due_date", "due_on", "due"]},
                        {"name": "status", "synonyms": ["status"]},
                        {"name": "project", "synonyms": ["project"]},
                    ],
                    "relations": [{"field": ["project"], "target": "project"}],
                },
                {
                    "name": "task_assignment",
                    "synonyms": ["task_assignment", "assignment", "taskassignment"],
                    "relations": [
                        {"field": ["task"], "target": "task"},
                        {"field": ["team_member", "member", "assignee"], "target": "team_member"},
                    ],
                },
            ]
        },
        "business_rules": [
            {
                "id": "choice_validation",
                "rule": "invalid task priority/status values are rejected",
                "classification": "required",
            }
        ],
    },
    "learning": {
        "title": "Learning Management",
        "request": (
            "Create a learning management application with a Django REST API and a React "
            "frontend where courses contain lessons, students enrol in courses, and each "
            "enrolment has a status."
        ),
        "paraphrase": (
            "Django REST API + React app for online classes: a class holds its sessions, "
            "learners sign up for a class, and each sign-up tracks whether it is active, "
            "finished or dropped."
        ),
        "plan": [
            {
                "name": "course",
                "fields": [
                    {"name": "title", "type": "str", "required": True},
                    {"name": "description", "type": "text"},
                ],
            },
            {
                "name": "lesson",
                "fields": [
                    {"name": "course", "type": "fk", "required": True, "related_to": "course"},
                    {"name": "title", "type": "str", "required": True},
                    {"name": "position", "type": "int", "default": 1},
                ],
            },
            {
                "name": "student",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "email", "type": "str"},
                ],
            },
            {
                "name": "enrollment",
                "fields": [
                    {"name": "course", "type": "fk", "required": True, "related_to": "course"},
                    {"name": "student", "type": "fk", "required": True, "related_to": "student"},
                    {
                        "name": "status",
                        "type": "str",
                        "choices": ["active", "completed", "dropped"],
                        "default": "active",
                    },
                    {"name": "enrolled_at", "type": "datetime"},
                ],
            },
        ],
        "expected": {
            "resources": [
                {"name": "course", "synonyms": ["course", "class"]},
                {"name": "lesson", "synonyms": ["lesson", "session", "module"]},
                {"name": "student", "synonyms": ["student", "learner"]},
                {
                    "name": "enrollment",
                    "synonyms": ["enrollment", "enrolment", "signup", "registration"],
                    "fields": [{"name": "status", "synonyms": ["status"]}],
                    "relations": [
                        {"field": ["course", "class"], "target": "course"},
                        {"field": ["student", "learner"], "target": "student"},
                    ],
                },
            ]
        },
        "business_rules": [
            {
                "id": "enrollment_status_choice",
                "rule": "invalid enrolment status is rejected",
                "classification": "required",
            }
        ],
    },
    "restaurant": {
        "title": "Restaurant Ordering",
        "request": (
            "Create a restaurant ordering application with a Django REST API and a React "
            "frontend where menu items belong to categories, customers place orders, and "
            "each order contains items with a quantity and a unit price, with an order status."
        ),
        "paraphrase": (
            "A Django and React app for a restaurant: dishes are grouped by type, guests "
            "place orders, and each order lists dishes with how many and what each costs, "
            "plus where the order stands."
        ),
        "plan": [
            {
                "name": "category",
                "fields": [{"name": "name", "type": "str", "required": True}],
            },
            {
                "name": "menu_item",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "price", "type": "decimal", "required": True},
                    {
                        "name": "category",
                        "type": "fk",
                        "required": True,
                        "related_to": "category",
                    },
                    {"name": "available", "type": "bool", "default": True},
                ],
            },
            {
                "name": "customer",
                "fields": [
                    {"name": "name", "type": "str", "required": True},
                    {"name": "phone", "type": "str"},
                ],
            },
            {
                "name": "order",
                "fields": [
                    {"name": "customer", "type": "fk", "required": True, "related_to": "customer"},
                    {
                        "name": "status",
                        "type": "str",
                        "choices": ["open", "preparing", "served", "paid"],
                        "default": "open",
                    },
                    {"name": "placed_at", "type": "datetime"},
                ],
            },
            {
                "name": "order_item",
                "fields": [
                    {"name": "order", "type": "fk", "required": True, "related_to": "order"},
                    {
                        "name": "menu_item",
                        "type": "fk",
                        "required": True,
                        "related_to": "menu_item",
                    },
                    {"name": "quantity", "type": "int", "default": 1},
                    {"name": "unit_price", "type": "decimal", "required": True},
                ],
            },
        ],
        "expected": {
            "resources": [
                {"name": "category", "synonyms": ["category", "menu_category"]},
                {"name": "menu_item", "synonyms": ["menu_item", "menuitem", "dish", "product"]},
                {"name": "customer", "synonyms": ["customer", "guest"]},
                {
                    "name": "order",
                    "synonyms": ["order"],
                    "fields": [{"name": "status", "synonyms": ["status"]}],
                    "relations": [{"field": ["customer", "guest"], "target": "customer"}],
                },
                {
                    "name": "order_item",
                    "synonyms": ["order_item", "orderitem", "line_item"],
                    "fields": [
                        {"name": "quantity", "synonyms": ["quantity", "qty"]},
                        {"name": "unit_price", "synonyms": ["unit_price", "price"]},
                    ],
                    "relations": [
                        {"field": ["order"], "target": "order"},
                        {"field": ["menu_item", "dish", "product"], "target": "menu_item"},
                    ],
                },
            ]
        },
        "business_rules": [
            {
                "id": "line_total",
                "rule": "an order total equals the sum of quantity x unit price",
                "classification": "reasonably implied if a total is exposed",
            },
            {
                "id": "unit_price_decimal",
                "rule": "unit_price round-trips exactly",
                "classification": "required",
            },
        ],
    },
}
