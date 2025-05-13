import sqlite3
from flask import render_template, request, url_for, flash, redirect, Blueprint, current_app
from werkzeug.exceptions import abort

blog_bp = Blueprint('blog', __name__)
Blog_database = '/home/Marc/Developpement/Web/mon_site/app/instance/database_blog.db'

def get_db_connection():
    conn = sqlite3.connect(Blog_database)
    conn.row_factory = sqlite3.Row
    return conn


def get_post(post_id):
    conn = get_db_connection()
    post = conn.execute('SELECT * FROM posts WHERE id = ?',(post_id,)).fetchone()
    conn.close()
    if post is None:
        abort(404)
    return post

@blog_bp.route('/blog')
def index():
    conn = get_db_connection()
    posts = conn.execute('SELECT * FROM posts').fetchall()
    conn.close()
    return render_template('index_blog.html', posts=posts)


@blog_bp.route('/blog/<int:post_id>')
def post(post_id):
    post = get_post(post_id)
    return render_template('post_blog.html', post=post)


@blog_bp.route('/blog/create', methods=('GET', 'POST'))
def create():
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']

        if not title:
            flash('Title is required!')
        else:
            conn = get_db_connection()
            conn.execute('INSERT INTO posts (title, content) VALUES (?, ?)',
                         (title, content))
            conn.commit()
            conn.close()
            return redirect(url_for('blog.index'))

    return render_template('create_blog.html')


@blog_bp.route('/blog/<int:id>/edit', methods=('GET', 'POST'))
def edit(id):
    post = get_post(id)

    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']

        if not title:
            flash('Title is required!')
        else:
            conn = get_db_connection()
            conn.execute('UPDATE posts SET title = ?, content = ?'
                         ' WHERE id = ?',
                         (title, content, id))
            conn.commit()
            conn.close()
            return redirect(url_for('blog.index'))

    return render_template('edit_blog.html', post=post)


@blog_bp.route('/blog/<int:id>/delete', methods=('POST',))
def delete(id):
    post = get_post(id)
    conn = get_db_connection()
    conn.execute('DELETE FROM posts WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('"{}" was successfully deleted!'.format(post['title']))
    return redirect(url_for('blog.index'))
