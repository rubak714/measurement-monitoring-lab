@echo off
rem Windows: lab status
docker compose exec laptop python -m measurelab.cli %*
