import database
database.init_db()
con = database.get_connection()
import sqlite3
con.row_factory = sqlite3.Row
rows = con.execute(
    "SELECT id,name,energie_mj_me,rohprotein_pct,rohfett_pct,rohfaser_pct,"
    "vit_e_mg,vit_a_ie,biotin_mcg,kupfer_mg,zink_mg,selen_mg,kalium_g,mangan_mg "
    "FROM futtermittel WHERE name LIKE ?",
    ("%Sonnenblumen%",)
).fetchall()
for r in rows:
    print(dict(r))
con.close()
