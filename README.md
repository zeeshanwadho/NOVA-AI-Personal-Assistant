# NOVA AI – Personal Assistant

A personal workspace built with Python Flask, MySQL, HTML, CSS, JavaScript, and the OpenAI API.

## Features
- User registration and sign-in with hashed passwords
- Personal tasks with due dates, completion, and deletion
- AI chat with saved conversation history
- PDF, DOCX, and TXT text extraction and AI summaries
- Responsive dashboard interface
- MySQL schema included

## Setup
1. Clone this repository.
2. Create and activate a Python virtual environment.
3. Install dependencies using: python -m pip install -r requirements.txt
4. Run database/schema.sql in MySQL Workbench or with: mysql -u root -p < database/schema.sql
5. Copy .env.example to .env and configure your local MySQL settings and a long random SECRET_KEY.
6. Add your own OpenAI API key to .env for AI features. Keep .env private.
7. Start the app using: python app.py
8. Open http://127.0.0.1:5000

Without an API key, registration and task management can still be used; AI features need the key.

## Security
Never commit .env, API keys, database passwords, or personal data. For production, disable Flask debug mode, use HTTPS, add CSRF protection and rate limiting, and configure secure session cookies. This is a learning starter project and needs hardening before public deployment.

## Structure
- app.py and config.py: Flask application and settings
- database/schema.sql: MySQL schema
- services/: AI and document helpers
- templates/: HTML pages
- static/: CSS and JavaScript

Choose a license before accepting outside contributions.
