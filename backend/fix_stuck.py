import sqlite3
conn = sqlite3.connect('proposals.db')
c = conn.cursor()
c.execute("UPDATE projects SET status='FAILED', error_message='Task failed during initial processing' WHERE status='TRANSCRIBING'")
print(f"Updated {c.rowcount} rows")
conn.commit()
c.execute("SELECT id, title, status, error_message FROM projects")
for r in c.fetchall():
    print(r)
conn.close()
