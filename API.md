# API

Base path: `/api/v1/`. All endpoints require authentication. Two mechanisms are supported:

- **Session** (for the UI) — `SessionAuthentication`.
- **Token** (for scripted clients and the aggregator) — `TokenAuthentication`.

Obtain a token:

```http
POST /api/v1/auth/token/
Content-Type: application/json

{"username": "lep_admin", "password": "demo-pass-123"}
```

```json
// 200 OK
{"token": "9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b"}
```

All subsequent requests:

```http
Authorization: Token <token>
```

## Role matrix

| Endpoint                         | LEP Admin                   | Country Admin | Country Officer | Anonymous |
| -------------------------------- | --------------------------- | ------------- | --------------- | --------- |
| `GET /countries/`                | all                         | own           | own             | 401       |
| `GET /countries/{id}/`           | any                         | own           | own             | 401 / 404 |
| `GET /dashboard/`                | 200                         | 403           | 403             | 401       |
| `GET /countries/{id}/dashboard/` | any                         | own           | own             | 401 / 403 |
| `GET /records/`                  | all                         | own country   | own country     | 401       |
| `POST /records/`                 | any (must specify country)  | own country   | own country     | 401       |
| `GET /users/`                    | all                         | own country   | own country     | 401       |

## Endpoints

### `GET /api/v1/countries/`

List countries the authenticated user may access.

```http
GET /api/v1/countries/?page=1
```

```json
// 200 OK
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {"id": 1, "code": "WES", "name": "Westeros", "is_active": true}
  ]
}
```

### `GET /api/v1/countries/{id}/`

Detail. Cross-country access returns **404** (the scoped queryset filters out the row, so the object is "not found" rather than "forbidden" — this avoids ID enumeration).

```http
GET /api/v1/countries/2/
```

```json
// 200 OK
{"id": 2, "code": "ESS", "name": "Essos", "is_active": true}

// 404 Not Found (cross-country)
{"detail": "Not found.", "code": "not_found"}
```

### `GET /api/v1/dashboard/`

Consolidated statistics across all countries. **LEP Administrator only.** Derived from `OperationalRecord` — nothing is hardcoded.

```http
GET /api/v1/dashboard/
```

```json
// 200 OK
{
  "countries": [
    {"country__code": "ESS", "country__name": "Essos", "total": 85, "active": 85, "graduated": 0},
    {"country__code": "ULT", "country__name": "Ulthos", "total": 95, "active": 95, "graduated": 0},
    {"country__code": "WES", "country__name": "Westeros", "total": 120, "active": 120, "graduated": 0}
  ],
  "totals": {"beneficiaries": 300, "active": 300}
}

// 403 Forbidden (non-LEP)
{"detail": "LEP Administrator role required.", "code": "permission_denied"}
```

### `GET /api/v1/countries/{id}/dashboard/`

Per-country operational statistics. Scoped to the user's country.

```http
GET /api/v1/countries/1/dashboard/
```

```json
// 200 OK
{
  "country": "WES",
  "total": 120,
  "by_status": [
    {"status": "ACTIVE", "n": 120}
  ],
  "by_program": [
    {"program": "Food Security", "n": 120}
  ]
}
```

```http
403 Forbidden (cross-country)
```

### `GET /api/v1/records/` and `POST /api/v1/records/`

Country-scoped operational records. Filters: `status`, `program`, `district`. Ordering: `registration_date`, `created_at`. Paginated at 20 per page.

```http
GET /api/v1/records/?status=ACTIVE&page=1
```

```json
// 200 OK
{
  "count": 120,
  "next": "http://testserver/api/v1/records/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "beneficiary_reference": "WES-0001",
      "country": 1,
      "country_code": "WES",
      "district": "Central",
      "program": "Food Security",
      "status": "ACTIVE",
      "registration_date": "2024-01-15",
      "created_at": "..."
    }
  ]
}
```

Create:

```http
POST /api/v1/records/
Content-Type: application/json

{
  "beneficiary_reference": "WES-0500",
  "program": "Education",
  "status": "REGISTERED",
  "district": "Northern",
  "registration_date": "2024-03-01"
}
```

```json
// 201 Created
{
  "id": 301,
  "beneficiary_reference": "WES-0500",
  "country": 1,
  "country_code": "WES",
  "district": "Northern",
  "program": "Education",
  "status": "REGISTERED",
  "registration_date": "2024-03-01",
  "created_at": "..."
}
```

**`country` is read-only in the serializer.** `perform_create` sets it from `request.user` for scoped roles. An LEP Administrator must specify it explicitly. A Country Officer attempting to POST `"country": 2` (Essos) will have the record created in **their own country** (Westeros) — this is verified by `test_cannot_post_record_into_other_country`.

Validation errors:

```json
// 400 Bad Request
{
  "registration_date": ["Registration date cannot be in the future."],
  "district": ["Required in this country."]
}
```

### `GET /api/v1/users/`

List users, filtered by role and country scope. Non-LEP roles see only users in their own country.

```http
GET /api/v1/users/
```

```json
// 200 OK
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {"id": 2, "username": "wes_admin", "role": "COUNTRY_ADMIN", "country": 1, "country_code": "WES"},
    {"id": 3, "username": "wes_officer", "role": "COUNTRY_OFFICER", "country": 1, "country_code": "WES"}
  ]
}
```

## Rate limits

| Scope           | Rate    | Applied to               |
| --------------- | ------- | ------------------------ |
| `anon`          | 20/min  | Unauthenticated requests |
| `user`          | 120/min | Authenticated baseline   |
| `records_write` | 30/min  | `POST /records/`         |
| `dashboard`     | 60/min  | Both dashboard endpoints |

Exceeding a limit returns:

```json
// 429 Too Many Requests
{
  "detail": "Request was throttled. Expected available in 42 seconds.",
  "code": "throttled"
}
```

## Error envelope

All errors normalize to `{detail, code}` for single-detail errors, or `{field: [messages]}` for validation. Unhandled server errors return:

```json
// 500 Internal Server Error
{"detail": "Internal server error.", "code": "server_error"}
```

No stack traces, model names, or query fragments are exposed. Verified by `test_error_response_does_not_leak_internals`.

## Pagination

Page-number pagination, 20 per page. Response shape is `{count, next, previous, results}`. `next`/`previous` are absolute URLs.

## Filtering and ordering

`records` supports `?status=`, `?program=`, `?district=` (exact match via `django-filter`) and `?ordering=registration_date` / `?ordering=-registration_date` via DRF `OrderingFilter`.

## HTTP status codes used

| Code | Meaning                                             |
| ---- | --------------------------------------------------- |
| 200  | OK                                                  |
| 201  | Created                                             |
| 400  | Validation error                                    |
| 401  | Unauthenticated                                     |
| 403  | Authenticated but not permitted (role or country)   |
| 404  | Not found (also returned for scoped-out objects)    |
| 429  | Throttled                                           |
| 500  | Unhandled server error (sanitized)                  |
