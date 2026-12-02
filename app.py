"""
Lab 10 - Streamlit web app with DB-API (SQLite + MySQL)
Domain : Insurance Claims & Premium Analytics
Run    : streamlit run app.py
"""
import csv
import os
import sqlite3
from contextlib import contextmanager

import pandas as pd
import streamlit as st

try:
    import mysql.connector
except ImportError:                      # MySQL is optional; SQLite still works
    mysql = None

# ------------------------------------------------------------------ config
HERE = os.path.dirname(os.path.abspath(__file__))
SQLITE_FILE = os.environ.get("SQLITE_PATH", os.path.join(HERE, "insurance.db"))
CSV_FILE = os.path.join(HERE, "insurance.csv")        # optional Kaggle file
MYSQL_DB = "insurance_db"

COLUMNS = ["id", "age", "sex", "bmi", "children", "smoker", "region", "charges"]
NUMERIC = ["age", "bmi", "children", "charges"]
CATEGORICAL = {"sex": ["male", "female"], "smoker": ["yes", "no"],
               "region": ["northeast", "northwest", "southeast", "southwest"]}
OPERATORS = {"=": "=", ">": ">", "<": "<", ">=": ">=", "<=": "<="}   # whitelist

SAMPLE_DATA = [
    (19, "female", 27.90, 0, "yes", "southwest", 16884.92),
    (18, "male",   33.77, 1, "no",  "southeast",  1725.55),
    (28, "male",   33.00, 3, "no",  "southeast",  4449.46),
    (33, "male",   22.71, 0, "no",  "northwest", 21984.47),
    (32, "male",   28.88, 0, "no",  "northwest",  3866.86),
    (31, "female", 25.74, 0, "no",  "southeast",  3756.62),
    (46, "female", 33.44, 1, "no",  "southeast",  8240.59),
    (37, "female", 27.74, 3, "no",  "northwest",  7281.51),
    (60, "female", 36.01, 0, "no",  "northeast", 28923.14),
    (62, "female", 26.29, 0, "yes", "southeast", 27808.73),
]

CREATE_SQLITE = """
CREATE TABLE IF NOT EXISTS policyholders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    age INTEGER NOT NULL CHECK (age > 0),
    sex TEXT NOT NULL CHECK (sex IN ('male','female')),
    bmi REAL NOT NULL,
    children INTEGER NOT NULL DEFAULT 0,
    smoker TEXT NOT NULL CHECK (smoker IN ('yes','no')),
    region TEXT NOT NULL,
    charges REAL NOT NULL)"""

CREATE_MYSQL = """
CREATE TABLE IF NOT EXISTS policyholders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    age INT NOT NULL,
    sex ENUM('male','female') NOT NULL,
    bmi DECIMAL(5,2) NOT NULL,
    children INT NOT NULL DEFAULT 0,
    smoker ENUM('yes','no') NOT NULL,
    region VARCHAR(20) NOT NULL,
    charges DECIMAL(10,2) NOT NULL)"""


# ------------------------------------------------- 1. connectivity (DB-API)
@contextmanager
def db_session(backend, cfg):
    """Open a connection + cursor; commit on success, rollback on error, always close."""
    conn = cur = None
    try:
        if backend == "SQLite":
            conn, ph = sqlite3.connect(SQLITE_FILE), "?"
        else:
            if mysql is None:
                raise RuntimeError("mysql-connector-python is not installed")
            conn, ph = mysql.connector.connect(**cfg, database=MYSQL_DB), "%s"
        cur = conn.cursor()
        yield cur, ph
        conn.commit()
    except Exception:
        if conn is not None:
            conn.rollback()
        raise
    finally:
        if cur is not None:
            cur.close()
        if conn is not None:
            conn.close()


def init_db(backend, cfg):
    """Create database/table and seed it if empty."""
    if backend == "MySQL":
        if mysql is None:
            raise RuntimeError("mysql-connector-python is not installed")
        boot = mysql.connector.connect(**cfg)
        try:
            c = boot.cursor()
            c.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_DB}")
            c.close()
            boot.commit()
        finally:
            boot.close()
    with db_session(backend, cfg) as (cur, ph):
        cur.execute(CREATE_SQLITE if backend == "SQLite" else CREATE_MYSQL)
        cur.execute("SELECT COUNT(*) FROM policyholders")
        if cur.fetchone()[0] == 0:
            rows = SAMPLE_DATA
            if os.path.exists(CSV_FILE):
                with open(CSV_FILE, newline="") as f:
                    rows = [(int(r["age"]), r["sex"], float(r["bmi"]), int(r["children"]),
                             r["smoker"], r["region"], float(r["charges"])) for r in csv.DictReader(f)]
            marks = ", ".join([ph] * 7)
            cur.executemany("INSERT INTO policyholders (age, sex, bmi, children, smoker, region, charges) "
                            f"VALUES ({marks})", rows)


# ---------------------------------------------------------- CRUD functions
def to_frame(rows):
    df = pd.DataFrame(rows, columns=COLUMNS)
    for c in ("bmi", "charges"):
        df[c] = df[c].astype(float)      # MySQL returns Decimal
    return df


def validate_record(age, bmi, children, charges):
    errors = []
    if not 18 <= age <= 100:
        errors.append("Age must be between 18 and 100.")
    if not 10 <= bmi <= 60:
        errors.append("BMI must be between 10 and 60.")
    if not 0 <= children <= 10:
        errors.append("Children must be between 0 and 10.")
    if charges <= 0:
        errors.append("Charges must be greater than 0.")
    return errors


def insert_record(backend, cfg, rec):
    with db_session(backend, cfg) as (cur, ph):
        cur.execute("INSERT INTO policyholders (age, sex, bmi, children, smoker, region, charges) "
                    f"VALUES ({', '.join([ph] * 7)})", rec)
        return cur.lastrowid


def fetch_all(backend, cfg):
    with db_session(backend, cfg) as (cur, ph):
        cur.execute("SELECT * FROM policyholders ORDER BY id")
        return to_frame(cur.fetchall())


def search_records(backend, cfg, column, op, value):
    if column not in COLUMNS or op not in OPERATORS:   # column/operator can't be parameters
        raise ValueError("Invalid search criteria")
    with db_session(backend, cfg) as (cur, ph):
        cur.execute(f"SELECT * FROM policyholders WHERE {column} {OPERATORS[op]} {ph} ORDER BY id", (value,))
        return to_frame(cur.fetchall())


def get_record(backend, cfg, rec_id):
    with db_session(backend, cfg) as (cur, ph):
        cur.execute(f"SELECT * FROM policyholders WHERE id = {ph}", (rec_id,))
        row = cur.fetchone()
        return None if row is None else to_frame([row]).iloc[0]


def update_record(backend, cfg, rec_id, rec):
    with db_session(backend, cfg) as (cur, ph):
        sets = ", ".join(f"{c} = {ph}" for c in ("age", "sex", "bmi", "children", "smoker", "region", "charges"))
        cur.execute(f"UPDATE policyholders SET {sets} WHERE id = {ph}", (*rec, rec_id))
        return cur.rowcount


def delete_record(backend, cfg, rec_id):
    with db_session(backend, cfg) as (cur, ph):
        cur.execute(f"DELETE FROM policyholders WHERE id = {ph}", (rec_id,))
        return cur.rowcount


# --------------------------------------------------------------- UI helpers
def flash(kind, msg):
    st.session_state["flash"] = (kind, msg)


def show_flash():
    if "flash" in st.session_state:
        kind, msg = st.session_state.pop("flash")
        getattr(st, kind)(msg)


def record_form(prefix, d=None):
    """Shared input widgets for create and update. Returns the entered values."""
    d = d if d is not None else {"age": 30, "sex": "male", "bmi": 25.0, "children": 0,
                                 "smoker": "no", "region": "northeast", "charges": 5000.0}
    c1, c2 = st.columns(2)
    age = c1.number_input("Age", 0, 120, int(d["age"]), key=f"{prefix}_age")
    sex = c2.selectbox("Sex", CATEGORICAL["sex"], CATEGORICAL["sex"].index(d["sex"]), key=f"{prefix}_sex")
    bmi = c1.number_input("BMI", 0.0, 100.0, float(d["bmi"]), 0.1, key=f"{prefix}_bmi")
    children = c2.number_input("Children", 0, 20, int(d["children"]), key=f"{prefix}_kids")
    smoker = c1.selectbox("Smoker", CATEGORICAL["smoker"], CATEGORICAL["smoker"].index(d["smoker"]), key=f"{prefix}_smoker")
    region = c2.selectbox("Region", CATEGORICAL["region"], CATEGORICAL["region"].index(d["region"]), key=f"{prefix}_region")
    charges = st.number_input("Charges (insurance cost)", 0.0, 1_000_000.0, float(d["charges"]), 100.0, key=f"{prefix}_charges")
    return age, sex, bmi, children, smoker, region, charges


def record_label(df):
    return {int(r.id): f"#{int(r.id)} | {int(r.age)}y {r.sex}, smoker={r.smoker}, {r.region}, {r.charges:,.2f}"
            for r in df.itertuples()}


# -------------------------------------------------------------------- pages
def page_create(backend, cfg):
    st.subheader("Create: add a policyholder")
    with st.form("create_form", clear_on_submit=False):
        vals = record_form("c")
        submitted = st.form_submit_button("Insert record")
    if submitted:
        errors = validate_record(vals[0], vals[2], vals[3], vals[6])
        if errors:
            for e in errors:
                st.error(e)
        else:
            try:
                new_id = insert_record(backend, cfg, vals)
                st.success(f"Record inserted successfully with id {new_id}.")
            except Exception as e:
                st.error(f"Insert failed: {e}")


def page_read(backend, cfg):
    st.subheader("Read: view and search records")
    mode = st.radio("Show", ["All records", "Search by criterion"], horizontal=True, key="read_mode")
    if mode == "All records":
        df = fetch_all(backend, cfg)
    else:
        col = st.selectbox("Search column", COLUMNS, key="search_col")
        if col in CATEGORICAL:
            op, value = "=", st.selectbox("Value", CATEGORICAL[col])
        elif col == "id":
            op, value = "=", int(st.number_input("Value", 1, step=1))
        else:
            op = st.selectbox("Condition", list(OPERATORS), key="search_op")
            value = st.number_input("Value", value=30.0 if col != "charges" else 10000.0)
            if col in ("age", "children"):
                value = int(value)
        df = search_records(backend, cfg, col, op, value)
    if df.empty:
        st.warning("No records found.")
        return
    m1, m2, m3 = st.columns(3)
    m1.metric("Records", len(df))
    m2.metric("Average charges", f"{df.charges.mean():,.2f}")
    m3.metric("Highest charges", f"{df.charges.max():,.2f}")
    st.dataframe(df, hide_index=True)


def page_update(backend, cfg):
    st.subheader("Update: modify a record")
    df = fetch_all(backend, cfg)
    if df.empty:
        st.warning("No records available to update.")
        return
    labels = record_label(df)
    rid = st.selectbox("Select record (id)", list(labels), format_func=labels.get)
    rec = get_record(backend, cfg, rid)
    if rec is None:
        st.error("Record not found.")
        return
    with st.form(f"update_form_{rid}"):
        vals = record_form(f"u{rid}", rec)
        submitted = st.form_submit_button("Update record")
    if submitted:
        errors = validate_record(vals[0], vals[2], vals[3], vals[6])
        if errors:
            for e in errors:
                st.error(e)
        else:
            try:
                if update_record(backend, cfg, rid, vals):
                    flash("success", f"Record {rid} updated successfully.")
                    st.rerun()
                else:
                    st.error(f"No record with id {rid}.")
            except Exception as e:
                st.error(f"Update failed: {e}")


def page_delete(backend, cfg):
    st.subheader("Delete: remove a record")
    df = fetch_all(backend, cfg)
    if df.empty:
        st.warning("No records available to delete.")
        return
    labels = record_label(df)
    rid = st.selectbox("Select record (id)", list(labels), format_func=labels.get)
    st.dataframe(df[df.id == rid], hide_index=True)
    st.warning(f"You are about to permanently delete record {rid}.")
    confirm = st.checkbox("Yes, I want to delete this record", key=f"confirm_{rid}")
    if st.button("Delete record", type="primary", disabled=not confirm):
        try:
            if delete_record(backend, cfg, rid):
                flash("success", f"Record {rid} deleted successfully.")
                st.rerun()
            else:
                st.error(f"No record with id {rid}.")
        except Exception as e:
            st.error(f"Delete failed: {e}")


# --------------------------------------------------------------------- main
def main():
    st.set_page_config(page_title="Insurance Premium Manager", page_icon="🛡️", layout="wide")
    st.title("🛡️ Insurance Claims & Premium Analytics")
    st.caption("CRUD application using Streamlit and Python DB-API")

    st.sidebar.header("Settings")
    backend = st.sidebar.selectbox("Database", ["SQLite", "MySQL"])
    cfg = {}
    if backend == "MySQL":
        cfg = {"host": st.sidebar.text_input("Host", os.environ.get("MYSQL_HOST", "localhost")),
               "user": st.sidebar.text_input("User", os.environ.get("MYSQL_USER", "root")),
               "password": st.sidebar.text_input("Password", os.environ.get("MYSQL_PASSWORD", ""), type="password")}
        port = os.environ.get("MYSQL_PORT")
        if port:
            cfg["port"] = int(port)
    page = st.sidebar.radio("Navigation", ["Create", "Read", "Update", "Delete"], key="nav")

    try:
        init_db(backend, cfg)
    except Exception as e:
        st.error(f"Could not connect to {backend}: {e}")
        st.info("Check the MySQL server is running and the credentials in the sidebar are correct.")
        st.stop()
    st.sidebar.success(f"Connected to {backend}")

    show_flash()
    {"Create": page_create, "Read": page_read, "Update": page_update, "Delete": page_delete}[page](backend, cfg)


main()