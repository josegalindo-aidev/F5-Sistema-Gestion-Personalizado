# API contract for the restaurant frontend — Sprint 1

This document describes the local implementation on `feature/pedidos-pagos`.
It is a work in progress and is not yet available in `sprint/1`.
Start the API locally and open `/docs` for the interactive specification.

## Customer flow

- `GET /menus` and `GET /menus/{menu_id}`: visitors can browse active menus without logging in.
  The list accepts `limit` and `offset` and defaults to active menus for every role. Staff can
  request inactive menus explicitly with `menu_activo=0`.
- `POST /clientes`: register with `nombre`, `apellido`, `email`, `password`, and optional
  `telefono`. Returns 201 and public customer details. The backend requires a password
  between 15 and 128 characters; customers cannot select their role.
- `POST /auth/login`: send an `application/x-www-form-urlencoded` form with the customer's
  email in `username` and their password in `password`. Returns `access_token` and `token_type`.
- For authenticated routes, send `Authorization: Bearer <access_token>`.
- `GET /auth/me`: get the current authenticated identity.
- `POST /pedidos`: create an order for the authenticated customer. Example body:

  ```json
  {"menus": [{"menu_id": 1, "cantidad": 2}]}
  ```

  The backend determines prices and the order total. Do not send `cliente_id` or `importe`.
- `GET /pedidos` and `GET /pedidos/{pedido_id}`: list or view the customer's own orders.
- `DELETE /pedidos/{pedido_id}`: cancel an eligible pending order.
- `POST /pedidos/{pedido_id}/pago`: register a **simulated** payment for the customer's order.
  Example body: `{"metodo_pago": "tarjeta"}`. Supported values are `tarjeta` and `efectivo`.
  This does not process a real payment. The backend determines the amount.
- `GET /pedidos/{pedido_id}/pago`: view the payment of an accessible order.
- `GET` and `PATCH /clientes/{cliente_id}`: view and update the customer's own profile.

## Staff flow

- `GET /pedidos`: staff can list orders; `estado`, `fecha`, `empleado_id`, `sin_asignar`,
  `limit` and `offset` are optional filters.
- `PATCH /pedidos/{pedido_id}/asignacion`: claim an eligible order as the authenticated employee.
- `PATCH /pedidos/{pedido_id}/estado`: finish an assigned order using `{"estado":"finalizado"}`.
- Dishes: staff can read `/platos`; creation, partial updates and deletion require admin.
- Menus: admin can create, update and retire menus. `DELETE /menus/{menu_id}` deactivates the
  menu instead of deleting it; the menu and its order history remain.
- Customer, employee, user, role, payment, cash closing and CSV export administration routes
  require the permissions listed in `/docs` and are generally restricted to admin.

## Status codes

- `200` / `201`: successful read or update / creation.
- `400` / `422`: business validation / request validation error.
- `401` / `403`: missing or invalid login / insufficient permission.
- `404` / `409`: resource not found / conflict with business rules.
- `500`: internal error; the response does not expose database details.

Payment, some management flows, and their frontend contract still need end-to-end testing and
team review. Role permissions and the use of `POST /clientes` should be confirmed with the team.
