// Generated from the sealed ApplicationContract (app-b234acceptance).
// Do not edit: regenerate from the contract instead.


export const API_BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\/$/, "");

export type ApiErrorCode =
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

export interface Paginated<T> {
  count: number;
  results: T[];
}

export interface Customer {
  readonly id: number;
  name: string;
  readonly owner: number;
  readonly tenant: number;
}
export interface CustomerInput {
  name: string;
}

export interface Order {
  readonly id: number;
  name: string;
  quantity: number;
  readonly status: string;
  readonly owner: number;
  readonly tenant: number;
  note: string;
  customer_id: number;
}
export interface OrderInput {
  name: string;
  quantity: number;
  note?: string;
  customer_id?: number;
}

export function listCustomer(page = 1, pageSize = 25): Promise<Paginated<Customer>> {
  return request<Paginated<Customer>>("GET", `/api/customer/?page=${page}&page_size=${pageSize}`);
}

export function getCustomer(id: number): Promise<Customer> {
  return request<Customer>("GET", `/api/customer/${id}/`);
}

export function createCustomer(body: CustomerInput): Promise<Customer> {
  return request<Customer>("POST", "/api/customer/", body);
}

export function listOrder(page = 1, pageSize = 25): Promise<Paginated<Order>> {
  return request<Paginated<Order>>("GET", `/api/order/?page=${page}&page_size=${pageSize}`);
}

export function getOrder(id: number): Promise<Order> {
  return request<Order>("GET", `/api/order/${id}/`);
}

export function createOrder(body: OrderInput): Promise<Order> {
  return request<Order>("POST", "/api/order/", body);
}

export function updateOrder(id: number, body: Partial<OrderInput>): Promise<Order> {
  return request<Order>("PATCH", `/api/order/${id}/`, body);
}

export function transitionOrderShip(id: number): Promise<Order> {
  return request<Order>("POST", `/api/order/${id}/transitions/ship/`);
}

export function getSession(): Promise<SessionState> {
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
