# SwiftRoute - Modern URL Shortener & Analytics

A full-featured URL Shortener built with FastAPI, SQLite, and a modern responsive Tailwind CSS UI. It features instant URL shortening, custom slugs, QR code generation, detailed click analytics, and REST API endpoints.

## Features

- **Fast & Compact**: Clean Base62 slug generation with optional custom aliases.
- **Built-in Analytics**: Tracks click counts, timestamps, referrers, and user agents.
- **Visual QR Codes**: Generates SVG QR codes for every shortened link dynamically.
- **Dual Interface**: Modern dashboard UI with copy-to-clipboard, deletion, and quick stats modal, alongside a full JSON REST API.
- **Zero-Config Database**: SQLite with WAL mode for concurrency and zero external setup.
- **Test Coverage**: Pytest suite covering shortening, redirection, custom aliases, duplicate handling, and analytics tracking.

## Directory Structure

```text
├── app/
│   ├── __init__.py
│   ├── database.py   # SQLite schema and query methods
│   ├── schemas.py    # Pydantic request/response models
│   └── utils.py      # Slug generator, validation, and QR helper
├── static/
│   ├── css/custom.css
│   └── js/main.js
├── templates/
│   ├── base.html
│   ├── index.html
│   └── stats.html
├── tests/
│   ├── __init__.py
│   └── test_main.py
├── .gitignore
├── main.py
├── requirements.txt
└── README.md
```

## Quickstart

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the server**:
   ```bash
   uvicorn main:app --reload --port 8000
   ```

3. **Access the application**:
   - Web Dashboard: `http://localhost:8000/`
   - Interactive API Docs: `http://localhost:8000/docs`

4. **Run tests**:
   ```bash
   pytest -v
   ```
