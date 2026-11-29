import sqlite3

c = sqlite3.connect("hisaab_bol.db")
n = c.execute(
    "DELETE FROM employers WHERE name = 'string' "
    "AND id NOT IN (SELECT employer_id FROM transactions)"
).rowcount
c.commit()
print("Employers removed:", n)