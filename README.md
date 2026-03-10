# Al-Noor Mechanical Parts - POS System (SPA)

A robust, high-performance Single Page Application (SPA) for retail Point of Sale, built with Flask and Vanilla JavaScript.

## Tech Stack
- **Backend:** Python (Flask), SQLAlchemy (SQLite), Flask-Migrate
- **Frontend:** HTML5, CSS3 (Vanilla), JavaScript (Vanilla, Module Pattern), Bootstrap 5
- **Security:** Flask-Limiter, Flask-WTF (CSRF), Bleach (Sanitization)
- **Performance:** Flask-Compress, In-memory Product Caching, Debounced Search

## Key Features
- **SPA Architecture:** Zero page reloads for a seamless experience.
- **Product Management:** Full CRUD with real-time stock indicators.
- **Atomic Transactions:** Checkout logic ensures data integrity.
- **Dynamic Dashboard:** Real-time stats and low stock alerts.
- **Receipt System:** Instant browser-based receipt printing.
- **Responsive Design:** Optimized for shops using desktops or tablets.

## Setup Instructions
1.  **Clone the repository.**
2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Initialize Database:**
    ```bash
    flask init-db
    ```
4.  **Run the Application:**
    ```bash
    python app.py
    ```
5.  Access at `http://localhost:5000`

## Author
Senior Full-Stack Engineer (Audit & Overhaul)
