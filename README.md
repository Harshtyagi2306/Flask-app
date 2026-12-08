# Task Tracker: a beginner DevOps project

This project is a small task list and a complete learning path through Git, Docker Compose, Flask, PostgreSQL, Nginx, GitHub Actions, Docker Hub, and Ansible. It assumes **Ubuntu or WSL2 with Ubuntu** for terminal commands. Replace every value in angle brackets, such as `<YOUR_DOCKERHUB_USERNAME>`; none is a real account, host, credential, or URL.

You can take either path:

1. **Free local path:** run all three containers on your computer, push the source to GitHub, and publish images to Docker Hub. No server is required.
2. **Optional deployment path:** add a reachable Ubuntu VM, then deploy with Ansible manually or from GitHub Actions.

## What you are building

```text
Browser --http://localhost:8080--> Nginx (web)
                                      |
                                  /api/*
                                      v
                              Flask/Gunicorn (api)
                                      |
                                 SQL over 5432
                                      v
                                PostgreSQL (db)
```

The browser contacts the one published Docker-host address. Its JavaScript uses relative URLs such as `/api/tasks`, so the same page works on localhost or a VM without hard-coded hosts, ports, or cross-origin configuration. Inside the private Compose network, Nginx resolves `api:8000` and Flask resolves `db:5432` using Compose service names. Neither internal port is published.

The application validates titles and booleans, uses parameterized SQL, and shows API errors in the page. `/api/health` makes a harmless database query and reports reachability without credentials.

## Project map

```text
.
├── .github/workflows/ci-cd.yml  # tests, publishes, optionally deploys
├── ansible/
│   ├── deploy.yml               # installs/updates the production stack
│   ├── inventory.example.ini    # example single-server inventory
│   └── requirements.yml         # no extra Ansible collections required
├── api/
│   ├── app.py                   # Flask routes and PostgreSQL access
│   ├── tests/test_app.py        # unit tests
│   ├── Dockerfile               # Gunicorn API image
│   └── requirements*.txt        # pinned Python packages
├── db/init/001_schema.sql       # first-volume database initialization
├── web/
│   ├── static/                  # browser HTML, CSS, and JavaScript
│   ├── nginx.conf               # static serving and /api proxy
│   └── Dockerfile               # Nginx frontend image
├── compose.yaml                 # production/common three-service model
├── compose.dev.yaml             # adds local image builds
└── .env.example                 # safe development examples
```

`.gitignore` excludes `.env`, private keys, credential folders, caches, and virtual environments. Do not force-add any of those files.

## 1. Install the local tools

Run these checks in an **Ubuntu or WSL2 Ubuntu terminal**:

```bash
git --version
docker --version
docker compose version
python3 --version
```

Install missing tools from their official instructions:

- [Git on Linux](https://git-scm.com/download/linux)
- [Docker Engine on Ubuntu](https://docs.docker.com/engine/install/ubuntu/) or [Docker Desktop with WSL2](https://docs.docker.com/desktop/features/wsl/)
- [Docker Compose plugin](https://docs.docker.com/compose/install/linux/)
- [Ansible installation](https://docs.ansible.com/ansible/latest/installation_guide/intro_installation.html) — needed only for the optional VM path

After Docker Engine installation, follow Docker's [Linux post-install steps](https://docs.docker.com/engine/install/linux-postinstall/) if you want to run Docker without `sudo`; log out and back in after joining the `docker` group. Membership grants root-equivalent Docker control, so use it only on a machine you trust.

GitHub Actions supplies a fresh Linux runner with Git and Docker. The workflow installs Python for unit tests, uses the runner's Docker/Compose for integration, and installs Ansible only in the optional deploy job.

## 2. Run locally

Run this in the **project root**, the folder containing `compose.yaml`:

```bash
cp .env.example .env
docker compose -f compose.yaml -f compose.dev.yaml config --services
docker compose -f compose.yaml -f compose.dev.yaml up -d --build --wait
docker compose -f compose.yaml -f compose.dev.yaml ps
```

The copied `.env` supplies explicitly development-only database credentials immediately before startup. Change its password if other people can access your computer. The override tells Compose to build local `web` and `api` images, so no published images are needed. Success means `config --services` prints exactly `web`, `api`, and `db`, and `ps` shows all three healthy.

Open <http://localhost:8080>. Add a task and mark it complete. To exercise the same public route from this terminal:

```bash
curl --fail http://localhost:8080/api/health
curl --fail -X POST http://localhost:8080/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"title":"Learn Docker Compose"}'
curl --fail http://localhost:8080/api/tasks
```

Success is a health JSON response, a newly created task, and then a JSON list containing it. To prove the named volume persists:

```bash
docker compose -f compose.yaml -f compose.dev.yaml down
docker compose -f compose.yaml -f compose.dev.yaml up -d --build --wait
curl --fail http://localhost:8080/api/tasks
```

The task should still be listed. PostgreSQL runs files under `/docker-entrypoint-initdb.d` only while creating an **empty** data directory. `CREATE TABLE IF NOT EXISTS` makes this schema script idempotent, but when the named volume already exists the image skips all initialization scripts. Future schema changes therefore need a migration rather than an edited init file.

Optionally run the API unit tests outside containers after creating an isolated Python environment:

```bash
python3 -m venv .venv
.venv/bin/pip install -r api/requirements-dev.txt
.venv/bin/pytest -q api/tests
```

Inspect health and logs with:

```bash
docker compose -f compose.yaml -f compose.dev.yaml ps
docker inspect --format '{{json .State.Health}}' task-tracker-db-1
docker compose -f compose.yaml -f compose.dev.yaml logs db
docker compose -f compose.yaml -f compose.dev.yaml logs web api
```

The database health check uses `pg_isready`; Compose waits for it before starting the API. The web container waits for the API health check.

## 3. Put the source on GitHub

In a browser, create a new **empty** repository at [GitHub's new repository page](https://github.com/new). Do not add a README, license, or `.gitignore there. In the **project root terminal**:

```bash
git init
git config user.name "<YOUR_NAME>"
git config user.email "<YOUR_EMAIL>"
git status
git add .
git status
git commit -m "Build Task Tracker DevOps project"
git branch -M main
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/<YOUR_REPOSITORY>.git
git push -u origin main
```

`git status` lets you review what will be recorded; `git add` stages it; `git commit` records a local snapshot; `git push` uploads commits. GitHub may ask you to authenticate according to its current HTTPS instructions. If `git remote add` says `origin` exists, inspect it first:

```bash
git remote -v
git remote set-url origin https://github.com/<YOUR_GITHUB_USERNAME>/<YOUR_REPOSITORY>.git
```

Do not change the remote until you have confirmed it points to the wrong repository.

## 4. Publish images to Docker Hub

In the Docker Hub browser UI, create two repositories with distinct names, for example `<YOUR_DOCKERHUB_USERNAME>/task-tracker-web` and `<YOUR_DOCKERHUB_USERNAME>/task-tracker-api`. Public repositories are simplest for this walkthrough. Then create a read/write [Docker Hub personal access token](https://docs.docker.com/security/for-developers/access-tokens/). Treat the token as a password.

This manual exercise is **optional** because GitHub Actions can build and publish. In the **project root terminal**, use a deliberately recognizable manual tag:

```bash
docker login --username <YOUR_DOCKERHUB_USERNAME>
docker build -t <YOUR_DOCKERHUB_USERNAME>/task-tracker-web:manual-demo ./web
docker build -t <YOUR_DOCKERHUB_USERNAME>/task-tracker-api:manual-demo ./api
docker push <YOUR_DOCKERHUB_USERNAME>/task-tracker-web:manual-demo
docker push <YOUR_DOCKERHUB_USERNAME>/task-tracker-api:manual-demo
docker pull <YOUR_DOCKERHUB_USERNAME>/task-tracker-web:manual-demo
docker pull <YOUR_DOCKERHUB_USERNAME>/task-tracker-api:manual-demo
docker logout
```

Paste the access token at the password prompt; do not put it in a command. Verify `manual-demo` on each repository's **Tags** page. Pushing a Dockerfile to GitHub stores build instructions and source. Pushing an image to Docker Hub stores the built, runnable filesystem layers. They are different operations.

## 5. Configure and watch GitHub Actions

On GitHub open **your repository → Settings → Secrets and variables → Actions**.

Add repository **Secrets**:

| Name | Value | Needed |
|---|---|---|
| `DOCKERHUB_USERNAME` | your Docker Hub username | publishing |
| `DOCKERHUB_TOKEN` | Docker Hub access token | publishing |
| `DEPLOY_SSH_PRIVATE_KEY` | complete private deployment key | optional deployment only |
| `DEPLOY_POSTGRES_PASSWORD` | a strong production database password | optional deployment only |

Add repository **Variables**:

| Name | Example shape | Needed |
|---|---|---|
| `WEB_IMAGE_REPOSITORY` | `<USER>/task-tracker-web` | publishing |
| `API_IMAGE_REPOSITORY` | `<USER>/task-tracker-api` | publishing |
| `ENABLE_DEPLOYMENT` | leave unset or `false` initially | deployment switch |
| `DEPLOY_HOST` | `<VM_PUBLIC_IP_OR_DNS>` | deployment only |
| `DEPLOY_USER` | `<DEPLOY_USER>` | deployment only |
| `DEPLOY_PORT` | `22` | deployment only |
| `DEPLOY_KNOWN_HOSTS` | verified full known_hosts line | deployment only |
| `DEPLOY_APP_DIRECTORY` | `/opt/task-tracker` | deployment only |
| `DEPLOY_APP_PORT` | `8080` | deployment only |
| `DEPLOY_POSTGRES_DB` | `tasktracker` | deployment only |
| `DEPLOY_POSTGRES_USER` | `tasktracker` | deployment only |

Keep `ENABLE_DEPLOYMENT` unset until the VM is ready. A pull request runs `unit-tests` then `integration-test`; it never publishes or deploys. A push/merge to `main` runs tests, then publishes web and API separately with the same complete Git commit SHA. Publishing requires the first two secrets and image repository variables, but no server settings. If enabled, deploy waits for **both** publish jobs.

Open the repository's **Actions** tab, choose **CI and CD**, open a run, and expand each job and step. A green check means that job completed. On integration failure the workflow prints Compose state and logs, then always deletes its temporary volume and containers.

## 6. Optional reachable Ubuntu VM deployment

A GitHub-hosted runner must be able to reach the VM's SSH port. A laptop behind a home router normally cannot receive that connection. Use a reachable Ubuntu VM and carefully restrict its firewall: expose SSH as required by your access design and expose the application port (default `8080`) to intended visitors.

The VM needs Docker Engine, the Compose plugin, Python 3, and a deployment account that can use `sudo` non-interactively because the playbook becomes root. On the **VM**, check:

```bash
docker --version
docker compose version
python3 --version
sudo -n true
sudo docker info
```

Follow the official Docker installation linked earlier if needed. Create a dedicated SSH key on your trusted administration computer, install only its public key in the deployment user's `~/.ssh/authorized_keys`, and keep the private key out of Git. Confirm manual SSH access.

On a trusted computer, verify the VM host key using the VM provider's console or documented fingerprint. Then capture the matching complete `known_hosts` line; do not blindly trust `ssh-keyscan` output. GitHub stores that verified line as `DEPLOY_KNOWN_HOSTS` and keeps host-key checking enabled.

### Manual Ansible deployment first

On the **trusted computer in the project root**, copy the inventory and replace its placeholders:

```bash
cp ansible/inventory.example.ini /tmp/task-tracker-inventory.ini
editor /tmp/task-tracker-inventory.ini
ansible -i /tmp/task-tracker-inventory.ini task_tracker -m ping --private-key <PATH_TO_DEPLOYMENT_PRIVATE_KEY>
```

Success from the connectivity check includes `pong`. Avoid putting a database password in shell history: create a protected environment file outside the repository, then source it. The example below prompts silently.

```bash
umask 077
read -rsp 'Production database password: ' DB_SECRET; echo
printf 'DEPLOY_POSTGRES_PASSWORD=%q\n' "$DB_SECRET" > /tmp/task-tracker-deploy.env
unset DB_SECRET
printf '%s\n' \
  'DEPLOY_WEB_IMAGE=<YOUR_DOCKERHUB_USERNAME>/task-tracker-web:<FULL_SUCCESSFUL_SHA>' \
  'DEPLOY_API_IMAGE=<YOUR_DOCKERHUB_USERNAME>/task-tracker-api:<FULL_SUCCESSFUL_SHA>' \
  'DEPLOY_POSTGRES_DB=tasktracker' \
  'DEPLOY_POSTGRES_USER=tasktracker' \
  'DEPLOY_APP_DIRECTORY=/opt/task-tracker' \
  'DEPLOY_APP_PORT=8080' >> /tmp/task-tracker-deploy.env
set -a
source /tmp/task-tracker-deploy.env
set +a
ansible-playbook -i /tmp/task-tracker-inventory.ini ansible/deploy.yml \
  --private-key <PATH_TO_DEPLOYMENT_PRIVATE_KEY>
unset DEPLOY_POSTGRES_PASSWORD
```

Delete `/tmp/task-tracker-deploy.env` when finished; it contains a real secret. The playbook creates the app directory, copies Compose and the schema, writes root-only `.env` mode `0600` with output suppressed, pulls the two selected app images, starts the stack, and checks `http://127.0.0.1:8080/api/health` on the VM. Open `http://<VM_PUBLIC_IP_OR_DNS>:8080` if the VM firewall permits it.

Normal `docker compose up` updates containers but leaves the named PostgreSQL volume intact. For public Docker Hub repositories the VM needs no registry login. For private repositories, log the VM's Docker daemon into Docker Hub using a least-privilege read-only token before deployment and maintain that credential securely; the playbook intentionally does not embed registry credentials.

After manual success, fill in all deployment-only GitHub values from the previous table and set `ENABLE_DEPLOYMENT` to exactly `true`. Push a commit to `main`, watch both publish jobs and then `deploy`, and open the VM URL. The workflow uses the stored key and verified known-hosts line and prevents overlapping production deployments.

## 7. Follow a complete release

Edit visible text in `web/static/index.html`, for example the introductory sentence. In the **project root**:

```bash
git diff
git add web/static/index.html
git commit -m "Update task tracker welcome text"
git push origin main
git rev-parse HEAD
```

Watch the Actions run. Copy the full SHA printed by `git rev-parse HEAD`, find that tag in both Docker Hub repositories, then inspect the VM:

```bash
ssh <DEPLOY_USER>@<VM_PUBLIC_IP_OR_DNS>
cd /opt/task-tracker
sudo docker compose images
sudo docker compose ps
```

Refresh the deployed page and confirm the new text. A task created before deployment should remain because the update did not remove the named database volume.

## 8. Roll back application images

Choose the full SHA from a previously successful Actions run and confirm both repositories contain it. On the same trusted machine used for manual Ansible, update only these environment values and rerun the playbook:

```bash
export DEPLOY_WEB_IMAGE=<YOUR_DOCKERHUB_USERNAME>/task-tracker-web:<PREVIOUS_FULL_SHA>
export DEPLOY_API_IMAGE=<YOUR_DOCKERHUB_USERNAME>/task-tracker-api:<PREVIOUS_FULL_SHA>
ansible-playbook -i /tmp/task-tracker-inventory.ini ansible/deploy.yml \
  --private-key <PATH_TO_DEPLOYMENT_PRIVATE_KEY>
```

The other `DEPLOY_*` environment variables, including the password, must still be loaded as in the protected-file procedure. This rolls back application images only. It does **not** restore an older database or reverse schema/data changes.

## What reads each YAML file?

| File | Reader and time | What you normally edit | Values resolved at read time |
|---|---|---|---|
| `compose.yaml` | Docker Compose locally, in CI, and on the VM | services, images, health, volumes | `${...}` from shell/`.env`; production image references come from Ansible-written `.env` |
| `compose.dev.yaml` | Docker Compose locally and in integration CI, merged after the common file | local build contexts | common-file environment substitution still applies; `.env` or CI environment supplies it |
| `.github/workflows/ci-cd.yml` | GitHub Actions on PRs/pushes | triggers, jobs, dependencies, steps | `${{ github.* }}`, `${{ secrets.* }}`, `${{ vars.* }}`, and job outputs |
| `ansible/deploy.yml` | `ansible-playbook` manually or in deploy job | host tasks and safe defaults | Ansible variables read from `DEPLOY_*` controller environment values |

Preview the merged development model using safe examples:

```bash
cp .env.example .env
docker compose -f compose.yaml -f compose.dev.yaml config
```

`config` validates interpolation and merging, but its rendered output can expose real environment values, including the database password. Do not paste or upload real rendered output. `docker compose config --services` is safer when only checking service names.

### Worked SHA example

Suppose Git creates SHA `0123456789abcdef0123456789abcdef01234567` (illustration only):

1. GitHub sets `GITHUB_SHA` to that value after tests pass.
2. `publish-web` pushes `<USER>/task-tracker-web:012345...4567`; `publish-api` independently pushes `<USER>/task-tracker-api:012345...4567`.
3. Their job outputs pass both complete references to deploy as `DEPLOY_WEB_IMAGE` and `DEPLOY_API_IMAGE`.
4. Ansible writes those references into `/opt/task-tracker/.env` on the VM, mode `0600`.
5. Docker Compose reads the committed/copied `compose.yaml`, substitutes `WEB_IMAGE` and `API_IMAGE` from that runtime file, pulls them, and recreates only what changed.

The source YAML and application files are committed to Git. GitHub expressions exist only while the runner interprets the workflow. The VM's runtime `.env` is generated during deployment and is never committed. Compose substitution happens each time Compose reads the file.

```text
PR/push -> unit tests -> three-service integration
                               |
                         push to main only
                               v
                    publish web + publish api
                               |
                       ENABLE_DEPLOYMENT=true
                               v
                       Ansible -> VM health
```

If tests fail, no image job runs. If either image fails to publish, deploy cannot run because it needs both jobs. If deployment fails its health check, the job is red and logs show the failing Ansible task; the prior database volume remains, but inspect the VM because containers may already have been updated.

## Troubleshooting

| Symptom | Check and likely fix |
|---|---|
| Port `8080` already in use | Set `WEB_PORT=8081` in `.env`, restart, and open port 8081. Check with `sudo ss -ltnp | grep ':8080'`. |
| Docker permission denied | Run `docker info`; complete Docker's Linux post-install steps, then log out/in. Do not make the Docker socket world-writable. |
| PostgreSQL unhealthy | `docker compose -f compose.yaml -f compose.dev.yaml ps` and `... logs db`; verify all `POSTGRES_*` values exist. A changed password does not rewrite credentials in an existing volume. |
| Nginx returns 502 | Run `... ps` and `... logs web api`; confirm API is healthy and Nginx uses the service name `api`, not localhost. |
| Wrong image/tag | Check Docker Hub Tags, GitHub variables, `git rev-parse HEAD`, and `docker compose images` on the VM. Both exact SHA tags must exist. |
| Docker Hub login/push fails | Use your username and an access token with write permission; check repository spelling and `docker logout` then `docker login`. |
| SSH/Ansible fails | Try plain `ssh -p <PORT> <USER>@<HOST>`, verify firewall reachability, key permissions, verified host key, Python 3, and `sudo -n true`. Use `ansible ... -m ping -vv` for detail. |

Stop local containers while preserving tasks:

```bash
docker compose -f compose.yaml -f compose.dev.yaml down
```

**Destructive: delete all local database data** only when you intentionally want a clean database:

```bash
docker compose -f compose.yaml -f compose.dev.yaml down -v
```

The `-v` operation removes the named volume and cannot be undone without a backup.

