# runs a .sql file on the database and prints the result of every select
# usage: python run_sql.py ../sql/04_quality_checks.sql

import os
import sys
import psycopg2
import sqlparse
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
conn = psycopg2.connect(os.environ['DATABASE_URL'])
cur = conn.cursor()

sql = open(sys.argv[1]).read()
for stmt in sqlparse.split(sql):
    if not sqlparse.format(stmt, strip_comments=True).strip():
        continue
    cur.execute(stmt)
    if cur.description:   # it was a select
        for row in cur.fetchall():
            print(row)

conn.commit()
conn.close()
