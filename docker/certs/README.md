# Extra CA certificates (optional)

Leave this folder empty unless your network inspects TLS traffic (common on bank and corporate
networks). If it does, put your proxy's root certificate here as a `.crt` file (PEM format) and
rebuild with `make demo`. The images trust it while they download packages.

`.crt` files in this folder are git-ignored. Never commit a certificate.
