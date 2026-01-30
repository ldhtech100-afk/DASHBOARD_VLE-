# CMO/SDM Dashboard System

This application tracks card issuance data across a district hierarchy (District -> SDM -> CMO -> VLE) and provides specific dashboards for analytics.

## Features
- **Hierarchical Structure:** 1 District Collector (DC), 7 Sub-Divisional Magistrates (SDMs), 24 Chief Medical Officers (CMOs).
- **Dashboards:**
  - **DC Dashboard:** District-wide overview, SDM performance comparison.
  - **SDM Dashboard:** Sub-division analytics, list of missing VLE reports.
  - **CMO Dashboard:** VLE tracking, daily report compliance.
- **Data Entry:** Dynamic form for VLEs to submit daily records.

## Deployment Instructions

### Prerequisites
- Python 3.8+
- `pip` (Python package installer)

### 1. Installation
Clone the repository and install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Database Initialization
To set up the database and seed it with the required structure (7 SDMs, 24 CMOs) and dummy data:
```bash
python init_db.py
```
*Note: This will reset the database (`instance/cmo_system.db`).*

### 3. Running the Server (Development)
```bash
python -m flask run
```
Access the application at `http://127.0.0.1:5000`.

### 4. Running for Production
Use a production WSGI server like `gunicorn`:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### 5. Deploying with a Production SQL Server
The application defaults to SQLite for local development. For production deployment, you should use a robust SQL server like PostgreSQL or MySQL.

1.  **Set the `DATABASE_URL` environment variable:**
    Configure your server environment to provide the connection string.
    *   **PostgreSQL:** `postgresql://username:password@localhost:5432/mydatabase`
    *   **MySQL:** `mysql+pymysql://username:password@localhost:3306/mydatabase`

2.  **Install the database driver:**
    *   For PostgreSQL: `pip install psycopg2-binary`
    *   For MySQL: `pip install pymysql`

3.  **Initialize the Database:**
    Run the initialization script (ensure `DATABASE_URL` is set when running this):
    ```bash
    export DATABASE_URL="postgresql://..."
    python init_db.py
    ```

## How to Insert Data
1. Navigate to the **Submit Record** page (e.g., `http://127.0.0.1:5000/submit`).
2. Select the **SDM District**.
3. Select the **CMO** from the dynamic dropdown.
4. Enter the **VLE Number**.
5. Select the **Date**.
6. Enter the **Number of Cards Issued**.
7. Click **Submit**.

## How to View Missing Reports
- **For SDMs:** Go to the SDM Dashboard (accessible from Landing Page). Look for the red "VLEs Missing Report Today" section.
- **For CMOs:** Go to the CMO Dashboard. The "Non-Compliant VLEs" list is at the top.
