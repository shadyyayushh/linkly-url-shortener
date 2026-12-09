
# Linkly – URL Shortener

A full-stack URL shortening application built with FastAPI, PostgreSQL, and JavaScript. Linkly converts long URLs into short, shareable links and provides click analytics through a modern dashboard.

## Features

- Shorten long URLs into compact links.
- Generate random short codes.
- Create custom aliases.
- Redirect users to original URLs.
- Track link clicks.
- View total URLs, total clicks, and average clicks.
- Search and paginate URL history.
- Delete shortened URLs.
- Rate limiting to prevent excessive requests.
- Persistent PostgreSQL database storage.
- Responsive dark-themed dashboard.
- REST API with automatic Swagger documentation.

## Technology Stack

**Backend:** Python, FastAPI

**Frontend:** HTML, CSS, JavaScript

**Database:** PostgreSQL (Neon)

**Libraries:** Psycopg, Pydantic, SlowAPI, Python-dotenv

**API Documentation:** Swagger UI

## Project Structure

```text

02_URL_Shortener/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   └── static/
│       ├── index.html
│       ├── style.css
│       └── script.js
│
├── screenshots/
│   ├── dashboard.png
│   ├── url-shortening.png
│   └── api-documentation.png
│
├── .gitignore
├── .env                  # Local only, not uploaded to GitHub
├── requirements.txt
├── test_db.py
└── README.md

```

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd 02_URL_Shortener
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file in the project root:

```env
DATABASE_URL=your_neon_postgresql_connection_string
BASE_URL=http://127.0.0.1:8001
```

Never commit your actual database credentials.

### 6. Initialize the database

```bash
python test_db.py
```

### 7. Start the application

```bash
uvicorn app.main:app --port 8001
```

Open the dashboard:

http://127.0.0.1:8001/


## Screenshots

### 1. Linkly Dashboard
![Linkly Dashboard](screenshots/dashboard.png)

### 2. URL Shortening
![Generated Short URL](screenshots/url-shortening.png)

### 3. API Documentation
![FastAPI Swagger Documentation](screenshots/api-documentation.png)



## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | / | Dashboard |
| GET | /health | Health check |
| POST | /shorten | Create short URL |
| GET | /{short_code} | Redirect to original URL |
| GET | /urls | List shortened URLs |
| GET | /search | Search URLs |
| GET | /stats | Dashboard statistics |
| GET | /analytics/{short_code} | Link analytics |
| DELETE | /urls/{short_code} | Delete a URL |

## API Documentation

FastAPI automatically generates interactive API documentation.

Swagger UI:

http://127.0.0.1:8001/docs

## Environment Variables

| Variable | Description |
|---|---|
| DATABASE_URL | PostgreSQL connection string |
| BASE_URL | Base address used to generate short links |

## Future Improvements

- Public cloud deployment.
- QR code generation.
- User authentication.
- Advanced analytics and visualizations.
- Expiring shortened links.

## Author

Developed as part of a portfolio project to demonstrate backend development, REST API design, database integration, and frontend development.
