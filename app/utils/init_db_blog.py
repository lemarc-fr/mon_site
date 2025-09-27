import sqlite3, os

connection = sqlite3.connect(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'instance/database_blog.db'))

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
