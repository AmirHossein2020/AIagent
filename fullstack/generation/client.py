"""The TypeScript client, generated from the same endpoint projection as the backend.

The client is the *only* place the generated frontend may call the API: it owns
the base URL, the session cookie, the CSRF header, the typed request/response
models and error normalisation. Components import functions from here and never
call ``fetch`` themselves, which is asserted by a source check in the tests.
"""

from fullstack.generation import api

HEADER = """// Generated from the sealed ApplicationContract ({contract_id}).
// Do not edit: regenerate from the contract instead.
"""


def _ts_type(field_type):
    return {
        "str": "string",
        "text": "string",
        "int": "number",
        "float": "number",
        "decimal": "string",
        "bool": "boolean",
        "date": "string",
        "datetime": "string",
    }.get(field_type, "string")


def _interface(name, entries, *, readonly=(), with_id=True):
    """One TS interface. A field is emitted once, read-only when server-owned."""
    read_only = set(readonly)
    lines = [f"export interface {name} {{"]
    if with_id:
        lines.append("  readonly id: number;")
    for field_name, field_type, required in entries:
        optional = "" if required else "?"
        prefix = "readonly " if field_name in read_only else ""
        lines.append(f"  {prefix}{field_name}{optional}: {_ts_type(field_type)};")
    lines.append("}")
    return "\n".join(lines)


def _function_name(endpoint):
    base = endpoint.resource
    if endpoint.verb == "read":
        return f"list{_pascal(base)}" if endpoint.collection else f"get{_pascal(base)}"
    if endpoint.verb == "transition":
        return f"transition{_pascal(base)}{_pascal(endpoint.transition)}"
    return f"{endpoint.verb}{_pascal(base)}"


def _pascal(value):
    parts = [part for part in str(value).replace("-", "_").split("_") if part]
    return "".join(part[:1].upper() + part[1:] for part in parts) or "Item"


def build_client(generation_input):
    header = HEADER.format(contract_id=generation_input.project.contract_id)
    lines = [header, ""]
    lines.append('export const API_BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\\/$/, "");')
    lines.append("")
    lines.append(
        """export type ApiErrorCode =
  | "not_authenticated"
  | "permission_denied"
  | "not_found"
  | "validation_error"
  | "conflict"
  | "invalid_transition"
  | "http_error"
  | "network_error";

export class ApiError extends Error {
  code: ApiErrorCode;
  status: number;
  details: Record<string, unknown>;

  constructor(code: ApiErrorCode, message: string, status = 0, details: Record<string, unknown> = {}) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

export interface SessionUser {
  id: number;
  username: string;
  is_staff: boolean;
  tenant_id: number | null;
}

export interface SessionState {
  authenticated: boolean;
  user: SessionUser | null;
  csrf_token: string;
}

function readCookie(name: string): string {
  const match = document.cookie.match(new RegExp("(^|; )" + name + "=([^;]*)"));
  return match ? decodeURIComponent(match[2]) : "";
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (method !== "GET" && method !== "HEAD") {
    const token = readCookie("csrftoken");
    if (token) headers["X-CSRFToken"] = token;
  }
  let response: Response;
  try {
    response = await fetch(API_BASE + path, {
      method,
      headers,
      credentials: "include",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    throw new ApiError("network_error", "The server could not be reached.", 0, {
      cause: String(error),
    });
  }
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  let payload: any = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }
  if (!response.ok) {
    const error = payload && payload.error ? payload.error : {};
    const fallback = response.status === 403 ? "permission_denied" : "http_error";
    const code: ApiErrorCode = (error.code as ApiErrorCode) || fallback;
    throw new ApiError(code, error.message || `Request failed (${response.status}).`, response.status, error.details || {});
  }
  return payload as T;
}
"""
    )
    lines.append("export interface Paginated<T> {\n  count: number;\n  results: T[];\n}\n")

    for resource in generation_input.resources:
        entries = tuple((name, field_type, True) for name, field_type, _ in api.response_fields(resource))
        server_owned = []
        if resource.owner_field:
            server_owned.append(resource.owner_field)
        if resource.tenant_field:
            server_owned.append(resource.tenant_field)
        if resource.states:
            server_owned.append("status")
        lines.append(_interface(api.model_name(resource), entries, readonly=tuple(server_owned)))
        input_entries = tuple(
            (field.name, field.type, field.required) for field in api.input_fields(resource)
        )
        relations = tuple((relation.name + "_id", "int", False) for relation in api.relation_fields(resource))
        lines.append(_interface(api.input_model_name(resource), input_entries + relations, with_id=False))
        lines.append("")

    for endpoint in api.build_endpoints(generation_input):
        resource = generation_input.resource(endpoint.resource)
        model = api.model_name(resource)
        name = _function_name(endpoint)
        if endpoint.verb == "read" and endpoint.collection:
            lines.append(
                f"export function {name}(page = 1, pageSize = 25): Promise<Paginated<{model}>> {{\n"
                f'  return request<Paginated<{model}>>("GET", `{endpoint.path}?page=${{page}}&page_size=${{pageSize}}`);\n'
                "}"
            )
        elif endpoint.verb == "read":
            lines.append(
                f"export function {name}(id: number): Promise<{model}> {{\n"
                f'  return request<{model}>("GET", `{endpoint.path.replace("{pk}", "${id}")}`);\n'
                "}"
            )
        elif endpoint.verb == "create":
            lines.append(
                f"export function {name}(body: {api.input_model_name(resource)}): Promise<{model}> {{\n"
                f'  return request<{model}>("POST", "{endpoint.path}", body);\n'
                "}"
            )
        elif endpoint.verb == "update":
            lines.append(
                f"export function {name}(id: number, body: Partial<{api.input_model_name(resource)}>): Promise<{model}> {{\n"
                f'  return request<{model}>("PATCH", `{endpoint.path.replace("{pk}", "${id}")}`, body);\n'
                "}"
            )
        elif endpoint.verb == "delete":
            lines.append(
                f"export function {name}(id: number): Promise<void> {{\n"
                f'  return request<void>("DELETE", `{endpoint.path.replace("{pk}", "${id}")}`);\n'
                "}"
            )
        elif endpoint.verb == "transition":
            lines.append(
                f"export function {name}(id: number): Promise<{model}> {{\n"
                f'  return request<{model}>("POST", `{endpoint.path.replace("{pk}", "${id}")}`);\n'
                "}"
            )
        lines.append("")

    lines.append(
        """export function getSession(): Promise<SessionState> {
  return request<SessionState>("GET", "/api/auth/session/");
}

export function getCsrf(): Promise<{ csrf_token: string }> {
  return request<{ csrf_token: string }>("GET", "/api/auth/csrf/");
}

export async function login(username: string, password: string): Promise<SessionState> {
  await getCsrf();
  return request<SessionState>("POST", "/api/auth/login/", { username, password });
}

export async function logout(): Promise<void> {
  await getCsrf();
  return request<void>("POST", "/api/auth/logout/");
}
"""
    )
    return "\n".join(lines)


__all__ = ["build_client"]
