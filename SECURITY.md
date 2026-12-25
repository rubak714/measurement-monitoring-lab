# Security

This is a learning lab for one computer. Please do not connect it to real instruments or open it to
the internet.

- Passwords live in `.env`, which is never committed. `.env.example` contains only demo values.
- Only Grafana is published, and only on `127.0.0.1`. Everybody on this computer can view the
  dashboard without a login.
- `python scripts/security_check.py` tests logins, access rules and network separation.
- Known gaps, such as missing encryption, are listed in [docs/LIMITATIONS.md](docs/LIMITATIONS.md).

Found a problem? Please open an issue in this repository.
