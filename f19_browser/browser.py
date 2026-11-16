"""A real browser session over a generated app, with UI-level helpers.

Everything here acts on the rendered DOM: tabs, fields, buttons, text. The
helpers describe *what a user does*, so a scenario never reaches for the API to
prove that the interface works.
"""

import time
from contextlib import contextmanager
from pathlib import Path

from f19_browser.results import FAIL, PASS, SKIP

DEFAULT_TIMEOUT = 10_000

# The generated shell is usually "<main class=\"app\">"; a real-LLM app may wrap
# the same content in a "<div class=\"app\">" and put its own <main> inside.
# The scenarios accept either, and the navigation group records which one was
# rendered instead of failing to drive the page at all.
SHELL = ".app"
SHELL_MAIN = "main.app"
# Every navigation control lives in a nav that is not the pager.
NAV_BUTTONS = (
    "xpath=//nav[not(contains(concat(' ', normalize-space(@class), ' '), ' pager '))]//button"
)
# The tab the application itself declares as the current page.
ACTIVE_TAB_BUTTONS = NAV_BUTTONS + "[@aria-current='page']"

TYPE_CONTROLS = {
    "str": ("input", "text"),
    "email": ("input", "text"),
    "text": ("textarea", None),
    "int": ("input", "number"),
    "float": ("input", "number"),
    "decimal": ("input", "number"),
    "bool": ("input", "checkbox"),
    "date": ("input", "date"),
    "datetime": ("input", "datetime-local"),
}


@contextmanager
def browser_context(headless=True, viewport=None, timezone_id=None, artifacts_dir=None):
    """A Chromium context, preferring browsers already installed on the machine.

    A bundled download is the last resort: the audit environment cannot afford
    one, and a system Edge/Chrome is the same engine.
    """
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        last_error = None
        launched = None
        for channel in ("msedge", "chrome", None):
            try:
                launched = playwright.chromium.launch(channel=channel, headless=headless)
                break
            except Exception as error:  # noqa: BLE001 - try the next browser
                last_error = error
        if launched is None:
            raise RuntimeError(f"no Chromium-based browser available: {last_error}")
        context = launched.new_context(
            viewport=viewport or {"width": 1280, "height": 900},
            timezone_id=timezone_id,
        )
        context.set_default_timeout(DEFAULT_TIMEOUT)
        # A page without a declared icon still makes the browser ask for
        # /favicon.ico, and the resulting 404 would be recorded as a console
        # error of the application. No generated app declares an icon, so the
        # request is answered by the harness instead of by a 404.
        context.route("**/favicon.ico", lambda route: route.fulfill(status=204, body=""))
        try:
            yield context
        finally:
            context.close()
            launched.close()


class UISession:
    """One page plus the case recorder, bound to a domain result."""

    def __init__(self, page, contract, result, domain, artifacts_dir, base_url=""):
        self.page = page
        self.contract = contract
        self.result = result
        self.domain = domain
        self.artifacts = Path(artifacts_dir)
        self.base_url = base_url.rstrip("/")
        self.artifacts.mkdir(parents=True, exist_ok=True)
        self.console_errors = []
        self.network_errors = []
        self.responses = []
        self._attach()

    # ------------------------------------------------------------- events
    def _attach(self):
        page = self.page
        page.on("console", self._on_console)
        page.on("pageerror", lambda error: self.console_errors.append(f"pageerror: {error}"))
        page.on("requestfailed", self._on_request_failed)
        page.on("response", self._on_response)

    IGNORED_URL_PARTS = ("favicon.ico", "@vite/client", "ws://", "/__vite", "sockjs")

    def _ignored(self, url):
        return any(part in (url or "") for part in self.IGNORED_URL_PARTS)

    def _on_console(self, message):
        if message.type != "error":
            return
        location = (message.location or {}).get("url", "")
        if self._ignored(location) or self._ignored(message.text):
            return
        self.console_errors.append(f"{message.text} ({location})" if location else message.text)

    def _on_request_failed(self, request):
        if self._ignored(request.url):
            return
        failure = request.failure or ""
        if "ERR_ABORTED" in failure:
            # The browser cancelled a request because the page navigated (or a
            # StrictMode remount dropped it). It is not a failure of the page
            # under test; injected failures surface as ERR_FAILED instead.
            return
        self.network_errors.append(f"{request.method} {request.url} -> {failure}")

    def _on_response(self, response):
        url = response.url
        if self._ignored(url) or url.endswith(".map"):
            return
        self.responses.append(f"{response.request.method} {url} -> {response.status}")
        del self.responses[:-40]
        if response.status >= 400 and "/src/" not in url:
            self.network_errors.append(f"{response.request.method} {url} -> {response.status}")

    def clear_events(self):
        self.console_errors.clear()
        self.network_errors.clear()
        self.responses.clear()

    def pending_errors(self):
        return list(self.console_errors), list(self.network_errors)

    # -------------------------------------------------------------- cases
    def screenshot(self, name):
        safe = "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)[:90]
        path = self.artifacts / f"{safe}.png"
        try:
            self.page.screenshot(path=str(path), full_page=True)
            return path.as_posix()
        except Exception:  # noqa: BLE001 - a screenshot is evidence, not a gate
            return ""

    def check(self, group, name, ok, expected, actual, page_label="", control="", action="", backend=""):
        status = PASS if ok else FAIL
        evidence = ""
        shot = ""
        if not ok:
            shot = self.screenshot(f"{group}-{name}")
            evidence = shot
            console, network = self.pending_errors()
        else:
            console, network = [], []
        self.result.add(
            group,
            name,
            status,
            page=page_label,
            control=control,
            action=action,
            expected=str(expected),
            actual=str(actual)[:2000],
            evidence=evidence,
            screenshot=shot,
            backend=backend,
            console_errors=console[-10:],
            network_errors=network[-10:],
        )
        return ok

    def skip(self, group, name, reason, page_label="", control=""):
        self.result.add(group, name, SKIP, page=page_label, control=control, actual=reason)
        return False

    def error(self, group, name, reason):
        self.result.add(group, name, "ERROR", actual=str(reason)[:2000])

    # ---------------------------------------------------------- navigation
    def goto(self, path="/"):
        from urllib.parse import urljoin

        url = path if path.startswith("http") else urljoin(self.base_url + "/", path.lstrip("/"))
        # A navigation aborts whatever the previous page had in flight; those
        # aborts are not defects of the page being loaded.
        self.clear_events()
        self.page.goto(url, wait_until="domcontentloaded")
        self.page.wait_for_selector(SHELL, timeout=DEFAULT_TIMEOUT)
        return self.page

    def title(self):
        return self.page.title()

    @property
    def heading(self):
        return self.page.locator(f"{SHELL} h1").first.inner_text()

    def shell_root(self):
        """Which shell root the app rendered: 'main.app', 'div.app' or ''."""
        for selector in (SHELL_MAIN, "div.app"):
            if self.page.locator(selector).count():
                return selector
        return ""

    def section(self, resource):
        return self.page.locator("section.page").filter(
            has=self.page.locator(f"h2:text-is('{resource.model}')")
        ).first

    def tabs(self):
        return self.page.locator(NAV_BUTTONS).all_inner_texts()

    def active_tabs(self):
        """The tabs the DOM marks as the current page (aria-current)."""
        return self.page.locator(ACTIVE_TAB_BUTTONS).all_inner_texts()

    def activate(self, resource):
        """Show the resource's page, by tab when tabs exist, by scroll otherwise."""
        section = self.section(resource)
        if section.count() and section.is_visible():
            return True, "already visible"
        tabs = self.page.locator(NAV_BUTTONS)
        if not tabs.count():
            # A shell that renders every page at once: the page exists or it
            # does not, and there is nothing to click.
            return False, "no navigation controls and the page is not rendered"
        for index in range(tabs.count()):
            tab = tabs.nth(index)
            label = tab.inner_text().strip()
            candidates = {
                resource.name.lower(),
                resource.model.lower(),
                _plural_label(resource.name),
            }
            if label.lower() in candidates:
                tab.click()
                break
        else:
            order = [item.name for item in self.contract.resources]
            if resource.name in order:
                tabs.nth(order.index(resource.name)).click()
        section.wait_for(state="visible", timeout=DEFAULT_TIMEOUT)
        return True, "clicked its tab"

    def visible_pages(self):
        return self.page.locator("section.page h2").all_inner_texts()

    # -------------------------------------------------------------- fields
    def control(self, field, prefix):
        if field.relation == "m2m":
            return self.page.locator(f'[aria-labelledby="{prefix}-{field.name}-label"]')
        return self.page.locator(f"#{prefix}-{field.name}")

    def control_shape(self, field, prefix):
        """What the DOM actually renders for this field."""
        locator = self.control(field, prefix)
        if not locator.count():
            return None
        if field.relation == "fk":
            return ("select", None)
        if field.relation == "m2m":
            return ("group", None)
        tag = locator.first.evaluate("node => node.tagName.toLowerCase()")
        kind = locator.first.get_attribute("type") if tag == "input" else None
        return (tag, kind)

    def fill(self, field, prefix, value=None, index=0):
        """Fill one control the way a user would, returning (label, action)."""
        locator = self.control(field, prefix)
        locator.wait_for(state="visible")
        if field.relation == "fk":
            self.wait_for_options(locator)
            return self.select_option(locator, required=field.required, index=index, value=value)
        if field.relation == "m2m":
            return self._check_options(locator, index=index)
        if field.type == "bool":
            locator.check()
            return "Yes", "check the checkbox"
        if field.choices:
            wanted = str(value if value is not None else sample_value(field, index))
            options = locator.locator("option")
            for position in range(options.count()):
                option = options.nth(position)
                if option.inner_text().strip() == wanted or option.get_attribute("value") == wanted:
                    locator.select_option(value=option.get_attribute("value"))
                    return wanted, f"choose {wanted!r}"
            raise AssertionError(f"{wanted!r} is not one of the rendered choices")
        sample = sample_value(field, index) if value is None else value
        locator.fill(str(sample))
        if field.type == "datetime":
            shown = self.page.evaluate("typed => new Date(typed).toLocaleString()", sample)
            return shown, f"type {sample}"
        if field.type == "date":
            return str(sample)[:10], f"type {sample}"
        return str(sample), f"type {sample}"

    def wait_for_options(self, select, timeout=8.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if select.locator("option").count() > 1:
                return True
            time.sleep(0.1)
        return False

    def select_option(self, select, required=True, index=0, value=None):
        options = select.locator("option")
        count = options.count()
        if value == "":
            # Clearing an optional relation means choosing the empty option.
            select.select_option(value="")
            return "—", "choose the empty option"
        if count <= 1:
            raise AssertionError(f"no selectable relation option (found {count})")
        choice = options.nth(min(1 + index, count - 1))
        label = choice.inner_text().strip()
        select.select_option(value=choice.get_attribute("value"))
        return label, f"select {label!r}"

    def _check_options(self, group, index=0):
        boxes = group.locator("input[type=checkbox]")
        if not boxes.count():
            raise AssertionError("no relation checkboxes rendered")
        picked = []
        for offset in range(min(index + 1, boxes.count())):
            box = boxes.nth(offset)
            box.check()
            picked.append(box.locator("xpath=following-sibling::span").first.inner_text().strip())
        return ", ".join(picked), f"check {len(picked)} option(s)"

    def submit_create(self, resource):
        section = self.section(resource)
        button = section.locator("form.item-form button[type=submit]")
        button.click()
        return button

    def items(self, resource):
        return self.section(resource).locator("li.item")

    def item_texts(self, resource):
        return [text.strip() for text in self.section(resource).locator("li.item").all_inner_texts()]

    def wait_for_items(self, resource, count, timeout=15.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.items(resource).count() == count:
                return True
            time.sleep(0.1)
        return False

    def form_error(self, resource, field):
        return self.section(resource).locator(f'p.field__error[role="alert"]')

    def alert(self, resource):
        return self.section(resource).locator('[role="alert"]')

    def open_edit(self, resource, item_index=0):
        item = self.items(resource).nth(item_index)
        item.locator("button:has-text('Edit')").click()
        item.locator("form.item__edit").wait_for(state="visible")
        return item

    def save_edit(self, item):
        item.locator("form.item__edit button[type=submit]").click()

    def delete_item(self, resource, item_index=0):
        self.items(resource).nth(item_index).locator("button:has-text('Delete')").click()

    def edit_prefix(self, item, resource):
        """The idPrefix the inline editor used, e.g. "book-7"."""
        for field in resource.fields:
            locator = item.locator(f'[id$="-{field.name}"]')
            if locator.count():
                control_id = locator.first.get_attribute("id") or ""
                return control_id[: -(len(field.name) + 1)]
        return ""

    def overflow(self):
        return self.page.evaluate(
            "() => ({scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth})"
        )


def _plural_label(name):
    base = name.replace("_", " ")
    if base.endswith("y"):
        return (base[:-1] + "ies").lower()
    if base.endswith(("s", "x", "ch", "sh")):
        return (base + "es").lower()
    return (base + "s").lower()


def sample_value(field, index=0):
    """A deterministic value for a field, chosen to be readable in the UI."""
    token = f"F19 {field.name.replace('_', ' ').title()} {index + 1}"
    if field.choices:
        # A constrained field can only take one of its own values.
        return field.choices[index % len(field.choices)]
    if field.type in {"str", "email"}:
        return token
    if field.type == "text":
        return f"{token} longer note"
    if field.type == "int":
        return [7, 12, 21][index % 3]
    if field.type in {"float", "decimal"}:
        return ["12.50", "99.95", "150.00"][index % 3]
    if field.type == "bool":
        return True
    if field.type == "date":
        return ["2024-05-06", "2023-11-30", "2025-01-15"][index % 3]
    if field.type == "datetime":
        return ["2024-05-06T09:30", "2024-12-31T23:45", "2025-02-03T07:05"][index % 3]
    if field.choices:
        return field.choices[index % len(field.choices)]
    return token
