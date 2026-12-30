# Silivance

**Know your silicon. Build with confidence.**

[![CI](https://github.com/Nimesh-Nagar/datasheet-finder/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/Nimesh-Nagar/datasheet-finder/actions/workflows/ci.yml)

Silivance finds the official documents for an electronic component (datasheets, reference manuals,
errata, user guides) together with its specs, price in ₹, stock, lifecycle status and compliance data.

Live: https://silivance.elementaliot.com · by [Elemental IoT](https://elementaliot.com)

## Run locally

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp ../.env.example ../.env        # then add your DigiKey API keys
uvicorn app.main:app --reload     # open http://localhost:8000
```

## Checks

```bash
cd backend
ruff check .
python -m pytest -q
```

Every pull request into `master` runs these checks in GitHub Actions; merging requires them to pass.

Part data, prices and photos from DigiKey.
