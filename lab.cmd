@echo off
rem Windows: .\lab.cmd status
docker compose exec laptop python -m measurelab.cli %*
