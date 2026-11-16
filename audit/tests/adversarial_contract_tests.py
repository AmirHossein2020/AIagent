"""Adversarial tests for the domain contract layer (core/domain.py).

Every test asserts the behaviour the audit brief requires, not the behaviour
the implementation happens to have. Tests that fail are real findings and are
reported as such; they are never relaxed to match the code.

Run:  venv/Scripts/python.exe -m unittest audit.tests.adversarial_contract_tests -v
"""

import json
import tempfile
import unittest
from pathlib import Path

from core.domain import (
    ArchitectureContractError,
    DomainContractError,
    bind_architecture,
    contract_from_plan,
    validate_resources,
)
from core.project_contract import validate_plan

REQUEST = (
    "Create a restaurant ordering app with a Django REST API and a React frontend "
    "where customers order menu items from categories and each order records its items."
)


def plan(resources, request=REQUEST, name="Audit Restaurant"):
    return validate_plan(
        {
            "project_name": name,
            "resources": resources,
            "backend_tasks": ["Implement the REST API"],
            "frontend_tasks": ["Implement the interface"],
        },
        request,
    )


def restaurant_resources():
    return [
        {"name": "category", "fields": [{"name": "name", "type": "str", "required": True}]},
        {
            "name": "menu_item",
            "fields": [
                {"name": "name", "type": "str", "required": True},
                {"name": "price", "type": "decimal", "required": True},
                {"name": "category", "type": "fk", "required": True, "related_to": "category"},
            ],
        },
        {
            "name": "order",
            "fields": [
                {"name": "customer_name", "type": "str", "required": True},
                {"name": "status", "type": "str", "choices": ["open", "paid"], "default": "open"},
                {"name": "note", "type": "text"},
            ],
        },
        {
            "name": "order_item",
            "fields": [
                {"name": "order", "type": "fk", "required": True, "related_to": "order"},
                {"name": "menu_item", "type": "fk", "required": True, "related_to": "menu_item"},
                {"name": "quantity", "type": "int", "default": 1},
            ],
        },
    ]


class MissingOrEmptyResources(unittest.TestCase):
    def test_missing_resources_is_never_reported_as_planned(self):
        result = validate_plan(
            {"project_name": "Audit Restaurant", "backend_tasks": [], "frontend_tasks": []}, REQUEST
        )
        self.assertFalse(result["domain_planned"])
        self.assertEqual([item["name"] for item in result["resources"]], ["restaurant"])

    def test_empty_resources_array_is_never_reported_as_planned(self):
        result = validate_plan(
            {
                "project_name": "Audit Restaurant",
                "resources": [],
                "backend_tasks": [],
                "frontend_tasks": [],
            },
            REQUEST,
        )
        self.assertFalse(result["domain_planned"])


class DuplicateNames(unittest.TestCase):
    def test_duplicate_resource_names_are_rejected(self):
        resources = restaurant_resources() + [
            {"name": "category", "fields": [{"name": "label", "type": "str", "required": True}]}
        ]
        with self.assertRaises(DomainContractError):
            validate_resources(resources, REQUEST)

    def test_duplicate_field_names_are_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {
                        "name": "member",
                        "fields": [
                            {"name": "email", "type": "str", "required": True},
                            {"name": "email", "type": "str"},
                        ],
                    }
                ],
                "library members",
            )


class InvalidTypes(unittest.TestCase):
    def test_invalid_scalar_type_is_rejected(self):
        for bad in ("string", "varchar", "money", "json", "list", "fk "):
            with self.subTest(type=bad):
                with self.assertRaises(DomainContractError):
                    validate_resources(
                        [{"name": "author", "fields": [{"name": "name", "type": bad}]}],
                        "authors",
                    )

    def test_field_name_must_be_snake_case(self):
        for bad in ("AuthorName", "author-name", "author name", "1author", ""):
            with self.subTest(name=bad):
                with self.assertRaises(DomainContractError):
                    validate_resources(
                        [{"name": "author", "fields": [{"name": bad, "type": "str"}]}],
                        "authors",
                    )


class Relationships(unittest.TestCase):
    def test_foreign_key_to_unknown_resource_is_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {
                        "name": "loan",
                        "fields": [
                            {"name": "book", "type": "fk", "required": True, "related_to": "book"}
                        ],
                    }
                ],
                "loans",
            )

    def test_many_to_many_to_unknown_resource_is_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {
                        "name": "book",
                        "fields": [
                            {"name": "authors", "type": "m2m", "related_to": "author"}
                        ],
                    }
                ],
                "books",
            )

    def test_foreign_key_cycle_is_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {
                        "name": "a",
                        "fields": [{"name": "b", "type": "fk", "required": True, "related_to": "b"}],
                    },
                    {
                        "name": "b",
                        "fields": [{"name": "a", "type": "fk", "required": True, "related_to": "a"}],
                    },
                ],
                "a b",
            )

    def test_self_referencing_foreign_key_is_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {
                        "name": "member",
                        "fields": [
                            {"name": "mentor", "type": "fk", "related_to": "member"}
                        ],
                    }
                ],
                "members",
            )

    def test_invalid_on_delete_is_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {"name": "book", "fields": [{"name": "title", "type": "str", "required": True}]},
                    {
                        "name": "loan",
                        "fields": [
                            {
                                "name": "book",
                                "type": "fk",
                                "required": True,
                                "related_to": "book",
                                "on_delete": "DELETE_ALL",
                            }
                        ],
                    },
                ],
                "loans",
            )

    def test_relation_without_target_is_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [{"name": "loan", "fields": [{"name": "book", "type": "fk", "required": True}]}],
                "loans",
            )

    def test_unknown_relation_token_is_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {"name": "book", "fields": [{"name": "title", "type": "str", "required": True}]},
                    {
                        "name": "loan",
                        "fields": [
                            {
                                "name": "book",
                                "type": "int",
                                "relation": "onetomany",
                                "related_to": "book",
                            }
                        ],
                    },
                ],
                "loans",
            )


class ChoicesDefaultsAndTypes(unittest.TestCase):
    def test_choices_on_unsupported_type_are_rejected(self):
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {
                        "name": "expense",
                        "fields": [
                            {"name": "amount", "type": "decimal", "choices": ["1.0", "2.0"]}
                        ],
                    }
                ],
                "expenses",
            )

    def test_default_that_does_not_match_the_type_is_rejected(self):
        cases = [
            {"name": "amount", "type": "decimal", "default": True},
            {"name": "due", "type": "date", "default": 20260101},
            {"name": "paid", "type": "bool", "default": "yes"},
            {"name": "count", "type": "int", "default": "many"},
        ]
        for case in cases:
            with self.subTest(field=case):
                with self.assertRaises(DomainContractError):
                    validate_resources([{"name": "expense", "fields": [case]}], "expenses")

    def test_required_field_with_default_cannot_lose_required(self):
        resources = validate_resources(
            [
                {
                    "name": "task",
                    "fields": [
                        {"name": "title", "type": "str", "required": True, "default": "x"}
                    ],
                }
            ],
            "tasks",
        )
        self.assertTrue(resources[0].fields[0].required)
        self.assertIsNone(resources[0].fields[0].default)

    def test_decimal_keeps_its_type(self):
        resources = validate_resources(
            [{"name": "expense", "fields": [{"name": "amount", "type": "decimal", "required": True}]}],
            "expenses",
        )
        self.assertEqual(resources[0].fields[0].type, "decimal")

    def test_datetime_and_date_keep_their_types(self):
        resources = validate_resources(
            [
                {
                    "name": "appointment",
                    "fields": [
                        {"name": "starts_at", "type": "datetime", "required": True},
                        {"name": "day", "type": "date"},
                    ],
                }
            ],
            "appointments",
        )
        self.assertEqual([field.type for field in resources[0].fields], ["datetime", "date"])

    def test_typo_in_a_field_key_must_not_silently_change_semantics(self):
        """A misspelled `required` must not quietly make a mandatory field optional."""
        with self.assertRaises(DomainContractError):
            validate_resources(
                [
                    {
                        "name": "expense",
                        "fields": [{"name": "amount", "type": "decimal", "requried": True}],
                    }
                ],
                "expenses",
            )


class ReservedAndUnsafeNames(unittest.TestCase):
    def test_reserved_orm_names_are_rejected(self):
        for reserved in ("id", "pk", "created_at"):
            with self.subTest(name=reserved):
                with self.assertRaises(DomainContractError):
                    validate_resources(
                        [{"name": "book", "fields": [{"name": reserved, "type": "int"}]}],
                        "books",
                    )

    def test_python_keywords_must_not_reach_the_generator(self):
        """A field named `class` would emit invalid Python; the contract must reject it."""
        with self.assertRaises(DomainContractError):
            validate_resources(
                [{"name": "book", "fields": [{"name": "class", "type": "str", "required": True}]}],
                "books",
            )


class Limits(unittest.TestCase):
    def test_nine_resources_are_rejected(self):
        resources = [
            {"name": f"entity_{index}", "fields": [{"name": "name", "type": "str", "required": True}]}
            for index in range(9)
        ]
        with self.assertRaises(DomainContractError):
            validate_resources(resources, "entities")

    def test_eight_resources_are_accepted(self):
        resources = [
            {"name": f"entity_{index}", "fields": [{"name": "name", "type": "str", "required": True}]}
            for index in range(8)
        ]
        self.assertEqual(len(validate_resources(resources, "entities")), 8)

    def test_seventeen_fields_are_rejected(self):
        fields = [{"name": f"field_{index}", "type": "str"} for index in range(17)]
        with self.assertRaises(DomainContractError):
            validate_resources([{"name": "wide", "fields": fields}], "wide")

    def test_limits_are_enforced_through_validate_plan(self):
        resources = [
            {"name": f"entity_{index}", "fields": [{"name": "name", "type": "str"}]}
            for index in range(9)
        ]
        with self.assertRaises(ValueError):
            plan(resources)


class ArchitectureBinding(unittest.TestCase):
    def setUp(self):
        self.plan = plan(restaurant_resources())
        self.contract = contract_from_plan(self.plan)

    def _architecture(self, apps=None, pages=None, components=None):
        return {
            "project_name": self.plan["project_name"],
            "backend_apps": apps
            if apps is not None
            else [item["name"] for item in self.plan["resources"]],
            "frontend_pages": pages
            if pages is not None
            else [f"{name.title()}Page" for name in self.contract.names()],
            "frontend_components": components if components is not None else [],
        }

    def test_exact_resource_apps_are_accepted(self):
        bound = bind_architecture(self.contract, self._architecture())
        self.assertEqual(bound.names(), [item["name"] for item in self.plan["resources"]])

    def test_architecture_may_not_omit_a_resource(self):
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(self.contract, self._architecture(apps=["category", "order"]))

    def test_architecture_may_not_add_a_resource(self):
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(
                self.contract,
                self._architecture(apps=[item["name"] for item in self.plan["resources"]] + ["payment"]),
            )

    def test_architecture_may_not_add_authentication_surface(self):
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(
                self.contract,
                self._architecture(pages=["LoginPage", "OrderPage"]),
            )

    def test_architecture_pages_are_attached_to_resources(self):
        bound = bind_architecture(
            self.contract,
            self._architecture(
                pages=["OrderPage", "MenuItemPage", "CategoryPage", "OrderItemPage"]
            ),
        )
        self.assertEqual(bound.get("order").page_name, "OrderPage")

    def test_truncated_architecture_is_rejected(self):
        with self.assertRaises(ArchitectureContractError):
            bind_architecture(self.contract, {"project_name": self.plan["project_name"]})

    def test_architecture_that_is_not_an_object_is_rejected(self):
        for bad in ([], "{}", None, 3):
            with self.subTest(value=bad):
                with self.assertRaises(ArchitectureContractError):
                    bind_architecture(self.contract, bad)


class PlanProvenance(unittest.TestCase):
    def test_plan_keeps_the_declared_domain_and_marks_it_planned(self):
        result = plan(restaurant_resources())
        self.assertTrue(result["domain_planned"])
        self.assertEqual(
            [item["name"] for item in result["resources"]],
            ["category", "menu_item", "order", "order_item"],
        )

    def test_out_of_scope_planner_tasks_are_dropped(self):
        result = validate_plan(
            {
                "project_name": "Audit Restaurant",
                "resources": restaurant_resources(),
                "backend_tasks": ["Add Stripe payments", "Implement the REST API"],
                "frontend_tasks": ["Write a Postman collection"],
            },
            REQUEST,
        )
        self.assertEqual(result["backend_tasks"], ["Implement the REST API"])
        self.assertEqual(result["frontend_tasks"], [])
        self.assertTrue(result["dropped_scope"])

    def test_plan_that_misses_required_resources_is_rejected(self):
        """A plan missing core resources of the request cannot be accepted.

        This test failed during the audit: conformance was measured against the
        plan, so a thin plan produced a READY project that ignored most of the
        request. `validate_plan` now compares the plan with the request and the
        test asserts the required behaviour, not the old behaviour.
        """
        with self.assertRaises(ValueError) as caught:
            plan(
                [{"name": "book", "fields": [{"name": "title", "type": "str", "required": True}]}],
                "Create a library system with books, authors, members and loans.",
            )
        self.assertIn("does not cover entities", str(caught.exception))

    def test_plan_covering_the_request_is_accepted(self):
        """The same check must not reject a plan that does cover the request."""
        covered = plan(
            [
                {"name": "book", "fields": [{"name": "title", "type": "str", "required": True}]},
                {"name": "author", "fields": [{"name": "name", "type": "str", "required": True}]},
                {"name": "member", "fields": [{"name": "name", "type": "str", "required": True}]},
                {
                    "name": "loan",
                    "fields": [
                        {"name": "book", "type": "fk", "related_to": "book", "required": True},
                        {"name": "member", "type": "fk", "related_to": "member", "required": True},
                    ],
                },
            ],
            "Create a library system with books, authors, members and loans.",
        )
        self.assertEqual(
            [item["name"] for item in covered["resources"]],
            ["book", "author", "member", "loan"],
        )


class GenerationPreservesContract(unittest.TestCase):
    """Types and optionality must survive into the generated Django source."""

    def setUp(self):
        from agents.domain_generator import DomainTemplateGeneratorAgent
        from core.domain import bind_architecture

        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        domain_plan = plan(restaurant_resources())
        contract = contract_from_plan(domain_plan)
        bind_architecture(
            contract,
            {
                "project_name": domain_plan["project_name"],
                "backend_apps": contract.names(),
                "frontend_pages": [resource.page_name for resource in contract.resources],
                "frontend_components": [
                    name for resource in contract.resources for name in resource.component_names
                ],
            },
        )
        generator = DomainTemplateGeneratorAgent()
        self.contract = contract
        self.workspace = type("W", (), {"root": self.root})()
        generator.generate_backend(self.workspace, contract)
        generator.generate_frontend(self.workspace, contract)

    def _models(self, app):
        return (self.root / "backend" / "apps" / app / "models.py").read_text(encoding="utf-8")

    def test_decimal_is_a_decimal_field_with_precision(self):
        source = self._models("menu_item")
        self.assertIn("DecimalField", source)
        self.assertIn("max_digits", source)
        self.assertIn("decimal_places", source)

    def test_foreign_keys_keep_their_target_and_on_delete(self):
        source = self._models("order_item")
        self.assertIn("ForeignKey", source)
        self.assertIn("MenuItem", source)
        self.assertIn("on_delete=models.CASCADE", source)

    def test_optional_text_field_is_optional_in_the_model(self):
        source = self._models("order")
        self.assertIn("blank=True", source)

    def test_optional_decimal_field_is_optional_in_the_model(self):
        """A planner field without `required` must not become mandatory."""
        from agents.domain_generator import DomainTemplateGeneratorAgent
        from core.domain import bind_architecture

        optional_plan = plan(
            [
                {
                    "name": "expense",
                    "fields": [
                        {"name": "amount", "type": "decimal"},
                        {"name": "count", "type": "int"},
                    ],
                }
            ],
            "Create an expense tracker.",
        )
        contract = contract_from_plan(optional_plan)
        bind_architecture(
            contract,
            {
                "project_name": optional_plan["project_name"],
                "backend_apps": contract.names(),
                "frontend_pages": [resource.page_name for resource in contract.resources],
                "frontend_components": [],
            },
        )
        root = self.root / "optional"
        DomainTemplateGeneratorAgent().generate_backend(type("W", (), {"root": root})(), contract)
        source = (root / "backend" / "apps" / "expense" / "models.py").read_text(encoding="utf-8")
        decimal_line = next(line for line in source.splitlines() if "amount =" in line)
        self.assertIn("null=True", decimal_line)
        self.assertIn("blank=True", decimal_line)

    def test_choices_are_emitted(self):
        source = self._models("order")
        self.assertIn("choices=", source)

    def test_many_to_many_and_datetime_survive(self):
        from agents.domain_generator import DomainTemplateGeneratorAgent

        library_plan = plan(
            [
                {"name": "author", "fields": [{"name": "name", "type": "str", "required": True}]},
                {
                    "name": "book",
                    "fields": [
                        {"name": "title", "type": "str", "required": True},
                        {"name": "authors", "type": "m2m", "related_to": "author"},
                        {"name": "published", "type": "date"},
                    ],
                },
                {
                    "name": "loan",
                    "fields": [
                        {"name": "book", "type": "fk", "required": True, "related_to": "book"},
                        {"name": "due_at", "type": "datetime", "required": True},
                        {"name": "returned_at", "type": "datetime"},
                    ],
                },
            ],
            "Create a library system with books, authors and loans.",
        )
        contract = contract_from_plan(library_plan)
        bind_architecture(
            contract,
            {
                "project_name": library_plan["project_name"],
                "backend_apps": contract.names(),
                "frontend_pages": [resource.page_name for resource in contract.resources],
                "frontend_components": [
                    name for resource in contract.resources for name in resource.component_names
                ],
            },
        )
        root = self.root / "library"
        generator = DomainTemplateGeneratorAgent()
        generator.generate_backend(type("W", (), {"root": root})(), contract)
        book = (root / "backend" / "apps" / "book" / "models.py").read_text(encoding="utf-8")
        loan = (root / "backend" / "apps" / "loan" / "models.py").read_text(encoding="utf-8")
        self.assertIn("ManyToManyField", book)
        self.assertIn("DateField", book)
        self.assertIn("DateTimeField", loan)


if __name__ == "__main__":
    unittest.main()
