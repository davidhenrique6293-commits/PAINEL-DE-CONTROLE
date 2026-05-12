import sqlite3 
conn =sqlite3 .connect ('data.db')
conn .row_factory =sqlite3 .Row 
cur =conn .cursor ()
cur .execute ("SELECT id, title, kind FROM contents WHERE kind='provas' ORDER BY id DESC LIMIT 20")
rows =cur .fetchall ()
for r in rows :
    print (dict (r ))
conn .close ()
