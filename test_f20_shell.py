"""F20: the frontend shell has one implementation and one contract.

These tests cover the parts a unit test *can* prove: the shell the generator
emits, the static violation detector, the replacement policy and the fact that a
model is never asked to author a shell. They deliberately do not claim that
navigation works — `f19_browser` drives the rendered DOM for that.
"""

import unittest
from pathlib import Path


def _contract():
    from core.domain import contract_from_plan
    from core.project_contract import validate_plan

    plan = validate_plan(
        {
            "project_name": "Shell Contract Probe",
            "project_type": "full_stack",
            "resources": [
                {
                    "name": "project",
                    "fields": [
                        {"name": "name", "type": "str", "required": True},
                        {"name": "archived", "type": "bool", "required": False},
                    ],
                },
                {
                    "name": "task",
                    "fields": [
                        {"name": "title", "type": "str", "required": True},
                        {"name": "due_date", "type": "date", "required": False},
                        {
                            "name": "project",
                            "type": "int",
                            "required": True,
                            "relation": "fk",
                            "related_to": "project",
                        },
                    ],
                },
            ],
        },
        "track projects and tasks",
    )
    return contract_from_plan(plan)


class CanonicalShellStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from agents.frontend_runtime import app_source

        cls.contract = _contract()
        cls.source = app_source(cls.contract)

    def test_the_shell_passes_its_own_contract(self):
        from agents.frontend_shell import canonical_shell_errors

        self.assertEqual(canonical_shell_errors(self.source, self.contract), [])

    def test_the_shell_has_one_main_app_root(self):
        self.assertEqual(self.source.count('<main className="app">'), 1)
        self.assertNotIn('<div className="app">', self.source)

    def test_the_shell_has_the_shared_tab_row(self):
        self.assertIn('<nav className="tabs" aria-label="Sections">', self.source)
        self.assertNotIn('className="nav"', self.source)

    def test_one_tab_per_resource_switches_the_page(self):
        for resource in self.contract.resources:
            with self.subTest(resource=resource.name):
                self.assertEqual(self.source.count(f'onClick={{() => setActive("{resource.name}")}}'), 1)

    def test_the_active_tab_is_marked_current_only_once(self):
        for resource in self.contract.resources:
            with self.subTest(resource=resource.name):
                marker = f'aria-current={{active === "{resource.name}" ? "page" : undefined}}'
                self.assertEqual(self.source.count(marker), 1)

    def test_each_page_is_rendered_behind_its_own_gate(self):
        for resource in self.contract.resources:
            with self.subTest(resource=resource.name):
                page = f"<{resource.page_name}"
                self.assertEqual(self.source.count(page), 1)
                self.assertIn(f'{{active === "{resource.name}" ? (\n          {page}', self.source)

    def test_the_shell_keeps_the_f18_page_props(self):
        for resource in self.contract.resources:
            with self.subTest(resource=resource.name):
                self.assertIn(f"items={{items.{resource.name}}}", self.source)
                self.assertIn(f'onCreate={{(payload) => create("{resource.name}", payload)}}', self.source)
                self.assertIn(
                    f'onUpdate={{(record, changes) => update("{resource.name}", record, changes)}}',
                    self.source,
                )
                self.assertIn(f'onDelete={{(record) => remove("{resource.name}", record)}}', self.source)

    def test_the_shell_keeps_the_crud_controller_and_error_surface(self):
        self.assertIn('import { useResources } from "./crud.js";', self.source)
        self.assertIn("const { items, error, create, update, remove } = useResources(resources);", self.source)
        self.assertIn('role="alert"', self.source)

    def test_the_shell_keeps_the_boolean_toggle(self):
        self.assertIn(
            'onToggle={(record) => update("project", record, { archived: !record.archived })}',
            self.source,
        )

    def test_the_stylesheet_styles_the_active_tab_by_class_and_aria(self):
        from agents.domain_generator import DomainTemplateGeneratorAgent

        css = DomainTemplateGeneratorAgent._css_source()
        self.assertIn(".tabs {", css)
        self.assertIn(".tab--active,", css)
        self.assertIn('.tab[aria-current="page"] {', css)


class ShellViolationTests(unittest.TestCase):
    """Each case is a shell F19 actually found in a real-LLM application."""

    @classmethod
    def setUpClass(cls):
        from agents.frontend_runtime import app_source

        cls.contract = _contract()
        cls.source = app_source(cls.contract)

    def test_the_canonical_shell_has_no_violation(self):
        from agents.frontend_shell import canonical_shell_errors

        self.assertEqual(canonical_shell_errors(self.source, self.contract), [])

    def test_a_div_app_root_is_rejected(self):
        from agents.frontend_shell import canonical_shell_errors

        broken = self.source.replace('<main className="app">', '<div className="app">').replace(
            "</main>", "</div>"
        )
        problems = canonical_shell_errors(broken, self.contract)
        self.assertTrue(any("<main className=\"" in problem for problem in problems), problems)

    def test_a_plain_nav_instead_of_tabs_is_rejected(self):
        from agents.frontend_shell import canonical_shell_errors

        broken = self.source.replace('<nav className="tabs" aria-label="Sections">', '<nav className="nav">')
        problems = canonical_shell_errors(broken, self.contract)
        self.assertTrue(any('nav className="tabs"' in problem for problem in problems), problems)

    def test_every_page_rendered_at_once_is_rejected(self):
        from agents.frontend_shell import canonical_shell_errors

        stacked = "\n".join(
            f"      <{resource.page_name} items={{items.{resource.name}}} />"
            for resource in self.contract.resources
        )
        broken = self.source.replace(
            self.source[self.source.index('        {active === "project"'): self.source.index("\n    </main>")],
            stacked,
        )
        problems = canonical_shell_errors(broken, self.contract)
        self.assertTrue(any("gate" in problem for problem in problems), problems)
        self.assertFalse(any("<main" in problem for problem in problems), problems)

    def test_an_unused_active_state_is_rejected(self):
        from agents.frontend_shell import canonical_shell_errors

        broken = self.source.replace('onClick={() => setActive("task")}', "onClick={() => {}}")
        problems = canonical_shell_errors(broken, self.contract)
        self.assertTrue(any('setActive("task")' in problem for problem in problems), problems)

    def test_a_missing_page_is_rejected(self):
        from agents.frontend_shell import canonical_shell_errors

        broken = self.source.replace("<TaskPage", "<UnusedPage")
        problems = canonical_shell_errors(broken, self.contract)
        self.assertTrue(any("TaskPage" in problem for problem in problems), problems)

    def test_a_styled_page_without_navigation_is_still_rejected(self):
        """The F18 acceptance list alone must not pass a shell."""
        legacy = (
            'import "./App.css";\n'
            "export default function App() {\n"
            "  const [active] = useState('project');\n"
            "  return (<main className=\"app\"><h1>Probe</h1>\n"
            "    <p role=\"alert\">error</p>\n"
            '    <ProjectPage items={items.project} />\n'
            "  </main>);\n"
            "}\n"
        )
        from agents.frontend_shell import canonical_shell_errors

        problems = canonical_shell_errors(legacy, self.contract)
        self.assertTrue(problems, "a shell with App.css, an h1 and an alert passed the contract")


class ReplacementPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from agents.frontend_runtime import app_source

        cls.contract = _contract()
        cls.source = app_source(cls.contract)

    def test_a_canonical_shell_is_kept(self):
        from core.orchestrator import shell_replacement_reason

        self.assertEqual(shell_replacement_reason(self.source, self.contract), "")

    def test_a_stacked_shell_is_replaced(self):
        from agents.frontend_shell import canonical_shell_errors
        from core.orchestrator import shell_replacement_reason

        stacked = "\n".join(
            [f"<{resource.page_name} items={{{{items.{resource.name}}}}} />" for resource in self.contract.resources]
        )
        broken = self.source.replace(
            self.source[self.source.index('        {active === "project"'): self.source.index("\n    </main>")],
            stacked,
        )
        reason = shell_replacement_reason(broken, self.contract)
        self.assertTrue(reason)
        self.assertTrue(any("gate" in problem for problem in canonical_shell_errors(broken, self.contract)))

    def test_a_foreign_shell_is_replaced(self):
        from core.orchestrator import shell_replacement_reason

        foreign = (
            '<div className="app"><h1>Probe</h1><nav className="nav">'
            '<button onClick={() => setActive("project")}>Projects</button></nav>'
            '<p role="alert">x</p></div>'
        )
        self.assertIn("<main", shell_replacement_reason(foreign, self.contract))

    def test_reachability_alone_is_a_different_question(self):
        """`app_reaches_every_page` still answers reachability only."""
        from agents.frontend_runtime import app_source
        from core.orchestrator import app_reaches_every_page

        self.assertTrue(app_reaches_every_page(app_source(self.contract), self.contract))
        stacked = "\n".join(
            f"<{resource.page_name} items={{items}} />" for resource in self.contract.resources
        )
        self.assertTrue(app_reaches_every_page(stacked, self.contract))
        hidden = f"<{self.contract.resources[0].page_name} items={{items}} />"
        self.assertFalse(app_reaches_every_page(hidden, self.contract))

    def test_the_shell_is_replaced_by_the_deterministic_one(self):
        from agents.frontend_runtime import app_source
        from core.orchestrator import shell_replacement_reason

        self.assertTrue(shell_replacement_reason('<div className="app" />', self.contract))
        self.assertEqual(shell_replacement_reason(app_source(self.contract), self.contract), "")


class StaticValidatorTests(unittest.TestCase):
    def setUp(self):
        import tempfile

        self.contract = _contract()
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        src = self.root / "frontend" / "src"
        src.mkdir(parents=True)
        (src / "App.css").write_text(".tabs { display: flex; }\n", encoding="utf-8")
        from agents.frontend_shell import default_app_config

        (src / "appConfig.js").write_text(default_app_config(self.contract), encoding="utf-8")
        self.app = src / "App.jsx"
        self.config = src / "appConfig.js"

    def tearDown(self):
        self.directory.cleanup()

    def _validator(self):
        from agents.validator import ProjectValidatorAgent

        return ProjectValidatorAgent()

    def test_the_canonical_shell_passes_static_validation(self):
        from agents.frontend_runtime import app_source

        self.app.write_text(app_source(self.contract), encoding="utf-8")
        self.assertTrue(self._validator().check_app_shell(self.root, contract=self.contract))

    def test_a_stacked_shell_fails_static_validation(self):
        from agents.frontend_runtime import app_source

        stacked = "\n".join(
            f"<{resource.page_name} items={{{{items}}}} />" for resource in self.contract.resources
        )
        source = app_source(self.contract).replace(
            self.app_source_pages(), stacked
        )
        self.app.write_text(source, encoding="utf-8")
        validator = self._validator()
        self.assertFalse(validator.check_app_shell(self.root, contract=self.contract))
        self.assertIn("gate", validator.last_error)

    def app_source_pages(self):
        from agents.frontend_runtime import app_source

        source = app_source(self.contract)
        return source[source.index('        {active === "project"'): source.index("\n    </main>")]

    def test_a_div_root_fails_static_validation(self):
        from agents.frontend_runtime import app_source

        source = app_source(self.contract).replace('<main className="app">', '<div className="app">')
        self.app.write_text(source, encoding="utf-8")
        validator = self._validator()
        self.assertFalse(validator.check_app_shell(self.root, contract=self.contract))
        self.assertIn("<main className", validator.last_error)

    def test_a_page_copy_that_misses_a_resource_fails(self):
        from agents.frontend_runtime import app_source

        self.app.write_text(app_source(self.contract), encoding="utf-8")
        self.config.write_text(
            'export const APP_SUBTITLE = "x";\nexport const PAGE_LABELS = { project: "Projects" };\n',
            encoding="utf-8",
        )
        validator = self._validator()
        self.assertFalse(validator.check_app_shell(self.root, contract=self.contract))
        self.assertIn("task", validator.last_error)

    def test_a_single_resource_scaffold_keeps_the_legacy_checks(self):
        self.app.write_text(
            'import "./App.css";\nexport default function App() {\n'
            '  return (<main className="app"><h1>Todo</h1></main>);\n}\n',
            encoding="utf-8",
        )
        validator = self._validator()
        self.assertTrue(validator.check_app_shell(self.root, require_error_surface=False))


class ShellOwnershipTests(unittest.TestCase):
    def test_the_default_page_copy_covers_every_resource(self):
        from agents.frontend_shell import app_config_errors, default_app_config

        contract = _contract()
        source = default_app_config(contract)
        self.assertEqual(app_config_errors(source, contract), [])
        for resource in contract.resources:
            self.assertIn(f"  {resource.name}:", source)

    def test_the_shell_reads_the_generated_fallback_when_copy_is_empty(self):
        from agents.frontend_runtime import app_source

        source = app_source(_contract())
        self.assertIn('import { APP_SUBTITLE, PAGE_LABELS } from "./appConfig.js";', source)
        for resource in _contract().resources:
            with self.subTest(resource=resource.name):
                self.assertIn(f'{{PAGE_LABELS["{resource.name}"] ?? "', source)

    def test_the_generator_never_asks_a_model_for_the_shell(self):
        from agents.frontend_generator import FrontendGeneratorAgent

        class ExplodingAi:
            def chat(self, **_kwargs):
                raise AssertionError("the model must not be asked to author the shell")

            def parse_json(self, _text):
                raise AssertionError("the model must not be asked to author the shell")

        agent = FrontendGeneratorAgent()
        agent.ai = ExplodingAi()
        contract = _contract()
        result = agent.generate(
            "track projects and tasks", "frontend/src/App.jsx", domain=contract
        )
        from agents.frontend_runtime import app_source
        from agents.frontend_shell import canonical_shell_errors

        self.assertEqual(result["path"], "frontend/src/App.jsx")
        self.assertEqual(result["content"], app_source(contract))
        self.assertEqual(canonical_shell_errors(result["content"], contract), [])

    def test_the_planner_does_not_schedule_a_shell_task(self):
        from agents.planner import PlannerAgent

        _, tasks = PlannerAgent().create_blueprint(
            {
                "project_name": "Shell Contract Probe",
                "project_type": "full_stack",
                "resources": [
                    {"name": "project", "fields": [{"name": "name", "type": "str", "required": True}]},
                    {"name": "task", "fields": [{"name": "title", "type": "str", "required": True}]},
                ],
                "backend_tasks": ["Implement the API"],
                "frontend_tasks": ["Implement the interface"],
                "resource": "project",
            }
        )
        self.assertEqual([task.file_path for task in tasks if task.file_path.endswith("App.jsx")], [])
        self.assertEqual(
            [task.file_path for task in tasks],
            ["frontend/src/appConfig.js"],
            "a domain project gives the model the page copy and nothing else",
        )


if __name__ == "__main__":
    unittest.main()
