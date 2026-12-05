# Order Desk

Generated from a sealed ApplicationContract by AIagent. The project is independent: it
does not call, embed or reproduce the inspected website.

- Contract: `app-b234acceptance`
- Payload: `a3beeb4bb5c495f455e7f90d9211cdb77339a3afd82e25fae514ab998864c114`
- Contract version: 1.1

## Layout

```
backend/    Django + Django REST Framework, session authentication
frontend/   React + Vite + TypeScript, calling the generated API client only
openapi/    openapi.json generated from the same endpoint list as the backend
```

## Backend

```bash
cd backend
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export DJANGO_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(50))')"
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Create an account with `python manage.py createsuperuser` (there is no self-registration by
design). Set the tenant with `tenant_id=` if the application is tenant scoped.

## Frontend

```bash
cd frontend
npm install
npm run dev        # proxies /api to 127.0.0.1:8000
npm run build
```

## API

| Method | Path | Operation | Access |
| --- | --- | --- | --- |
| GET | `/api/customer/` | `customer.read` | authenticated |
| GET | `/api/customer/{pk}/` | `customer.read` | authenticated |
| POST | `/api/customer/` | `customer.create` | authenticated |
| GET | `/api/order/` | `order.read` | authenticated |
| GET | `/api/order/{pk}/` | `order.read` | authenticated |
| POST | `/api/order/` | `order.create` | authenticated |
| PATCH | `/api/order/{pk}/` | `order.update` | owner |
| POST | `/api/order/{pk}/transitions/ship/` | `order.transition` | staff |

The OpenAPI document at `openapi/openapi.json` is generated from the same endpoint list,
and `frontend/src/api/client.ts` from that document's schemas.

## Environment

Copy `.env.example` and fill it in. No secret is committed; `DJANGO_SECRET_KEY` is required
outside the development fallback and `DJANGO_SECURE_COOKIES=1` turns on secure cookies.
