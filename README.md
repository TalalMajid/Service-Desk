# Service Desk

A containerized service request portal built with Flask and PostgreSQL. Users can submit service requests, track them with a request code, and view or update request status on a priority-sorted board. The app also exposes a JSON API and a health endpoint.

## Stack

- Python 3.12, Flask, and Gunicorn
- PostgreSQL 16
- Docker and Docker Compose

## Run with Docker Compose

1. Copy `.env.example` to `.env`:

   ```powershell
   Copy-Item .env.example .env
   ```

   On macOS or Linux, use `cp .env.example .env`.

2. Edit `.env` and set unique values for `SECRET_KEY` and `DB_PASSWORD`. Keep `.env` private; it is excluded from Git.
3. Build and start the services:

   ```sh
   docker compose up --build -d
   ```

4. Open [http://localhost:8080](http://localhost:8080). The host port can be changed with `HOST_PORT` in `.env`.
5. Check the app and database status at [http://localhost:8080/health](http://localhost:8080/health).

Compose starts the PostgreSQL database first and waits for its health check before starting the Flask app. PostgreSQL data is stored in the named `pgdata` volume. The application creates its tables on first use.

To view service logs:

```sh
docker compose logs -f
```

To stop the services while retaining database data:

```sh
docker compose down
```

To also delete the persisted database volume and all stored requests:

```sh
docker compose down -v
```

## Configuration

The `.env.example` file documents the supported environment variables. The main settings are:

| Variable | Purpose | Default |
| --- | --- | --- |
| `HOST_PORT` | Host port mapped to the web app | `8080` |
| `APP_PORT` | Port used inside the app container | `5000` |
| `APP_ENV` | Application environment | `production` in Compose |
| `ORG_NAME` | Name displayed by the portal | `Relay Service Desk` |
| `SECRET_KEY` | Flask session signing key | Set your own value |
| `DB_NAME` | PostgreSQL database name | `servicedesk` |
| `DB_USER` | PostgreSQL user | `relay` |
| `DB_PASSWORD` | PostgreSQL password | Set your own value |

Compose configures the app to reach PostgreSQL using the internal service hostname `db`.

## Features

- Submit requests with category and priority
- Track a request and its status history using its tracking code
- Review requests in Pending, In Progress, and Completed board columns
- Update request status from the board
- JSON API for listing, creating, retrieving, and updating requests
- Health endpoint reporting app and database status
- Persistent PostgreSQL data and container health checks

## JSON API

All endpoints are served from the same host and port as the web app.

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | App and database health |
| `GET` | `/api/requests` | List requests; optionally filter with `?status=Pending` |
| `GET` | `/api/requests/<code>` | Fetch one request by tracking code |
| `POST` | `/api/requests` | Create a request with a JSON body |
| `PATCH` | `/api/requests/<code>/status` | Update a request status with a JSON body |

Example request creation:

```sh
curl -X POST http://localhost:8080/api/requests \
  -H "Content-Type: application/json" \
  -d '{"title":"Projector issue","description":"The meeting room projector does not turn on.","requester_name":"Alex","requester_email":"alex@example.com","category":"IT Support","priority":"High"}'
```

The response includes a generated tracking `code`. Valid priorities are `Low`, `Medium`, `High`, and `Urgent`; valid statuses are `Pending`, `In Progress`, and `Completed`.

## Run locally without Docker

A PostgreSQL server must be available. Create and activate a Python virtual environment, install dependencies, configure `.env` for the local database (including `DB_HOST=localhost`), then run:

```sh
pip install -r requirements.txt
python app.py
```

The app listens on port `APP_PORT` (default `5000`). Docker Compose is the intended project setup.
