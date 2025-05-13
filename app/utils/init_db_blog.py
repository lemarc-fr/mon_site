import sqlite3

connection = sqlite3.connect('/home/Marc/Developpement/Web/mon_site/app/instance/database_blog.db')


import os

schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
with open(schema_path) as f:
    connection.executescript(f.read())

cur = connection.cursor()

cur.execute("INSERT INTO posts (title, content) VALUES (?, ?)",
            ('First Post', 'Content for the first post')
            )

cur.execute("INSERT INTO posts (title, content) VALUES (?, ?)",
            ('Second Post', 'Content for the second post')
            )

connection.commit()
connection.close()
