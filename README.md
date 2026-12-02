# Insurance Claims & Premium Analytics: Streamlit CRUD App

Lab Exercise 10, 2MCA-B Python Programming (MCA411-2).
A web interface for Create, Read, Update and Delete operations on the
Medical Cost Personal Dataset (age, sex, bmi, children, smoker, region, charges),
using Python DB-API with both **SQLite** and **MySQL**.

## Features
- Choose SQLite or MySQL from the sidebar; navigate Create / Read / Update / Delete.
- **Create:** form with input validation, success or error message.
- **Read:** all records in an interactive table, search by any column (equality for
  text columns, `= > < >= <=` for numbers), summary metrics, "No records found" message.
- **Update:** pick a record by id, edit it in a pre-filled form.
- **Delete:** pick a record by id, confirm with a checkbox before deleting.
- Parameterized queries everywhere, `commit()` / `rollback()` and guaranteed closing of
  cursor and connection (`db_session` context manager).

## Setup
```bash
pip install -r requirements.txt
streamlit run app.py
```
The app opens at http://localhost:8501.

**SQLite:** nothing to configure. `insurance.db` is created next to `app.py`
(or reuse your Lab 9 file by copying it here).

**MySQL:** start the MySQL server, select *MySQL* in the sidebar and enter host,
user and password. The `insurance_db` database and `policyholders` table are created
automatically (see `schema.sql`). Alternatively set environment variables
`MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD` (and `MYSQL_PORT`) before running.

**Full dataset:** place the Kaggle `insurance.csv` next to `app.py` before the first run
to load all 1,338 rows. Otherwise 10 sample records are inserted.

## Files
| File | Purpose |
|---|---|
| `app.py` | Streamlit application and DB-API functions |
| `requirements.txt` | Python dependencies |
| `schema.sql` | MySQL database and table definition |
