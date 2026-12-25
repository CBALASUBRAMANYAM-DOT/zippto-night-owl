import duckdb
con=duckdb.connect()
con.execute(open('sql/01_clean.sql').read())
for q in open('sql/02_questions.sql').read().split(';'):
    if q.strip(): print(q.strip().split('\n')[0]); print(con.sql(q).df().to_string(index=False))
