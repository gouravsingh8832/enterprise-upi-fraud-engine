import duckdb

con = duckdb.connect()
res = con.execute("SELECT COUNT(*) AS total_rows FROM 'data/paysim.csv'").df()
print(res)
