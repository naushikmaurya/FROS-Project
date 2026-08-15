# Deploying FROS to a single EC2 instance

This deploys the whole stack (Postgres + the ETL/analytics/forecasting
pipeline + the Streamlit dashboard) with Docker Compose on one EC2
instance. Estimated cost: a `t3.small` runs roughly $15/mo on-demand
(less if it's within your account's free-tier window, or if you stop
it when not actively demoing it).

## 1. Launch the EC2 instance

- AMI: Amazon Linux 2023
- Instance type: `t3.small` (2 vCPU / 2GB RAM -- `t3.micro`'s 1GB RAM
  is genuinely tight once Postgres + pandas + Streamlit are all
  running at once; small is the safer floor, not just a nice-to-have)
- Storage: 20GB gp3 (default 8GB is workable but leaves little room)
- Security group -- open these inbound ports:
  - `22` (SSH) -- restrict this to your own IP, not `0.0.0.0/0`
  - `80` (HTTP) -- the dashboard, `0.0.0.0/0` if you want it public
- Key pair: create or reuse one you have the `.pem` for

## 2. Install Docker + Compose on the instance

SSH in, then:
```bash
sudo dnf update -y
sudo dnf install -y docker git
sudo systemctl enable --now docker
sudo usermod -aG docker $USER
# log out and back in (or `newgrp docker`) for the group change to apply

# Docker Compose v2 plugin (not bundled with dnf's docker package)
mkdir -p ~/.docker/cli-plugins
curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 \
    -o ~/.docker/cli-plugins/docker-compose
chmod +x ~/.docker/cli-plugins/docker-compose
docker compose version   # confirms it's working
```

## 3. Get the project onto the instance

Either `git clone` your repo, or `scp` the folder up:
```bash
# from your local machine
scp -i your-key.pem -r FROS/ ec2-user@<instance-ip>:~/FROS
```

## 4. Run it

```bash
cd ~/FROS
docker compose up -d
```

What happens, in order:
1. `db` starts Postgres 16 and auto-runs everything in `sql/` (schema
   creation) on first boot only.
2. `etl` waits for `db` to report healthy, then runs the full pipeline
   (`run_pipeline.sh`) once and exits -- generates synthetic data,
   loads it, pulls real SEC data if the instance has outbound internet
   (it will, by default, unlike this sandbox), validates, computes
   ratios/health scores, forecasts, generates research reports.
3. `dashboard` starts Streamlit, reachable at `http://<instance-ip>/`.

Watch the ETL job specifically (it's the one doing real work first):
```bash
docker compose logs -f etl
```
Wait for `=== Pipeline complete. ===` before expecting real data in
the dashboard -- see the timing note in `docker-compose.yml` about
`depends_on` only guaranteeing the etl container *started*, not
*finished*.

## 5. Re-running the pipeline later

The `etl` container already ran and exited -- it won't re-run just
because the other containers are up. To pull fresh data and
recompute everything:
```bash
docker compose run --rm etl
```

## 6. Updating the code

```bash
git pull   # or re-scp changed files
docker compose up -d --build   # rebuilds the image, restarts dashboard,
                                 # re-runs etl if you also `run --rm etl`
```

## 7. Tearing down

```bash
docker compose down        # stops containers, KEEPS the Postgres volume
docker compose down -v     # also deletes the Postgres volume (full reset)
```

## Known first-boot gotcha

If you load the dashboard immediately after `docker compose up -d`
and see empty tables, that's the `etl` job still running (it takes a
couple minutes end-to-end, especially the SEC pull across 16
companies). Refresh once `docker compose logs etl` shows the
pipeline finished. This isn't a bug -- Compose has no built-in "wait
for this other job to actually finish" condition, only "wait for it
to start."

## Security notes for anything beyond a personal demo

This setup uses `postgres`/`postgres` as literal credentials and
exposes Postgres on port 5432 for convenience. That's fine for a
disposable portfolio demo you'll tear down, but before treating this
as anything more permanent:
- Change the Postgres password (update `docker-compose.yml`'s
  `POSTGRES_PASSWORD` and the `DATABASE_URL` values to match)
- Remove the `ports: - "5432:5432"` line under `db` so Postgres isn't
  reachable from outside the Docker network at all
- Put the dashboard behind HTTPS (e.g. an Nginx reverse proxy with
  Let's Encrypt, or an AWS Application Load Balancer with an ACM
  certificate) instead of plain HTTP on port 80
