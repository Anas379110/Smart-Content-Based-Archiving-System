# Smart Content-Based Archiving System

An archive you search by what is inside the documents, not by folder. Text files, PDFs and scanned images are read on upload (PDF text layer, Tesseract OCR for images), stored with versions and tags, and searched by content.

Live: https://smart-archiving-system.onrender.com/

## What is built
- Upload `.txt`, `.pdf` and image files (png, jpg, tiff, bmp), max 5 MB
- Full-text search inside the extracted content (PostgreSQL full-text search, with highlighted snippets)
- OCR for scanned images through Tesseract
- Tags and tag filter
- Versioning: uploading to an existing document adds a new version, search uses the latest
- Access levels: `public` and `restricted`; restricted documents show only with the admin token
- Uploading requires the admin token (`X-Admin-Token` header, set via `ADMIN_TOKEN`)
- Small web page for search and upload, JSON API under `/api`
- Sample documents load on first start

## Run
```
cd backend
pip install -r requirements.txt
ADMIN_TOKEN=choose-one uvicorn app.main:app
```
Or `docker compose up --build`. Set `DATABASE_URL` for PostgreSQL; without it SQLite is used.

## Stack
Python, FastAPI, SQLAlchemy, PostgreSQL, Tesseract OCR, Docker.
Elasticsearch, MinIO and React are not part of this version.
