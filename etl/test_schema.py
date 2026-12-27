import sqlite3

con = sqlite3.connect("study.db")
con.executescript(open("sql/01_schema.sql").read())
print(con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall())

# This should FAIL because check-out is before check-in
try:
    con.execute("INSERT INTO sessions VALUES (1, 1, 1, '2027-01-10 14:00:00', '2027-01-10 13:00:00')")
    print("Problem: bad row was accepted")
except sqlite3.IntegrityError as e:
    print("Good, bad row rejected:", e)