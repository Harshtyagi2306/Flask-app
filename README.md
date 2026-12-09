# Task Tracker

A simple task list app I built to learn DevOps. You can add tasks, see them, and mark them complete.

## What I used

- **Nginx** serves the website and passes `/api/` requests to the backend
- **Flask + Gunicorn** is the backend API (Python)
- **PostgreSQL** stores the tasks
- **Docker Compose** runs all three together
- **GitHub Actions** tests the code and publishes images automatically
- **Docker Hub** stores the built images
- **Ansible** is written for deploying to a server (not tested on a real server yet)

## How it works

```text
Browser -> Nginx (web) -> Flask/Gunicorn (api) -> PostgreSQL (db)
```

Only the web port (8080) is open to the outside. The API and database can only be reached inside the Docker network. The containers find each other by name (`api`, `db`).

## Project structure

```text
.github/workflows/ci-cd.yml   # the pipeline
ansible/                      # deployment playbook and inventory example
api/                          # Flask app, tests, Dockerfile
db/init/001_schema.sql        # creates the tasks table
web/                          # HTML/CSS/JS, nginx.conf, Dockerfile
compose.yaml                  # the three services
compose.dev.yaml              # builds images locally for development
.env.example                  # example settings
```

## Run it on your computer

You need Git and Docker installed.

```bash
cp .env.example .env
docker compose -f compose.yaml -f compose.dev.yaml up -d --build --wait
docker compose -f compose.yaml -f compose.dev.yaml ps
```

Then open http://localhost:8080 and add a task.

To check the API directly:

```bash
curl http://localhost:8080/api/health
curl http://localhost:8080/api/tasks
```

To stop (tasks are kept):

```bash
docker compose -f compose.yaml -f compose.dev.yaml down
```

Do **not** add `-v`. It deletes the database volume and all tasks.

## Run the tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r api/requirements-dev.txt
.venv/bin/pytest -q api/tests
```

## CI/CD pipeline

Every push to `main` runs these jobs in order:

1. **unit-tests** runs the API tests.
2. **integration-test** starts all 3 containers and checks the app through Nginx.
3. **publish-web** and **publish-api** build both images and push them to Docker Hub, tagged with the Git commit SHA.
4. **deploy** is optional. It uses Ansible to update a server. It is skipped unless `ENABLE_DEPLOYMENT` is set to `true`.

If a test fails, nothing is published.

### GitHub settings needed

- Secrets: `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`
- Variables: `WEB_IMAGE_REPOSITORY`, `API_IMAGE_REPOSITORY`

## Deploying to a server (optional)

1. Make an Ubuntu VM with Docker installed.
2. Open the SSH port and port 8080 in its firewall.
3. Copy `ansible/inventory.example.ini`, fill in your server details, and run the playbook:

```bash
ansible-playbook -i <your-inventory-file> ansible/deploy.yml
```

The playbook copies the compose file, writes the settings, pulls the images, starts the app, and checks `/api/health`.

To roll back, run it again with the previous commit's SHA. The database stays untouched.

## What I learned

- How Docker, images, and containers work
- How Compose connects services and keeps data in a named volume
- How Nginx works as a reverse proxy in front of Flask
- How to write a CI/CD pipeline with GitHub Actions
- Why you tag images with the commit SHA and never commit secrets like `.env`

## Status

- Working: local run, unit tests, integration test, image publishing to Docker Hub
- Written but not tested on a real server yet: Ansible deployment
