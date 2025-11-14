from flask import render_template, request, url_for, flash, redirect, Blueprint
from werkzeug.exceptions import abort
from app.models import db
from app.models.blog import Post

blog_bp = Blueprint(
    'blog', __name__,
    template_folder="../templates/blog",
    static_folder="../static/blog"
)

# Initialisation de données si la table est vide
def init_blog_data():
    if Post.query.count() == 0:
        posts = [
            Post(title="First Post", content="Content for the first post"),
            Post(title="Second Post", content="Content for the second post"),
        ]
        db.session.add_all(posts)
        db.session.commit()

# Récupère un post ou renvoie 404
def get_post(post_id):
    post = Post.query.get(post_id)
    if post is None:
        abort(404)
    return post

@blog_bp.route('/')
def index():
    posts = Post.query.order_by(Post.created.desc()).all()
    return render_template('index_blog.html', posts=posts)


@blog_bp.route('/<int:post_id>')
def post(post_id):
    post = get_post(post_id)
    return render_template('post_blog.html', post=post)


@blog_bp.route('/create', methods=('GET', 'POST'))
def create():
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')

        if not title:
            flash('Title is required!')
        else:
            new_post = Post(title=title, content=content)
            db.session.add(new_post)
            db.session.commit()
            flash(f'Post "{title}" created successfully!')
            return redirect(url_for('blog.index'))

    return render_template('create_blog.html')


@blog_bp.route('/<int:post_id>/edit', methods=('GET', 'POST'))
def edit(post_id):
    post = get_post(post_id)

    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')

        if not title:
            flash('Title is required!')
        else:
            post.title = title
            post.content = content
            db.session.commit()
            flash(f'Post "{title}" updated successfully!')
            return redirect(url_for('blog.index'))

    return render_template('edit_blog.html', post=post)


@blog_bp.route('/<int:post_id>/delete', methods=('POST',))
def delete(post_id):
    post = get_post(post_id)
    db.session.delete(post)
    db.session.commit()
    flash(f'Post "{post.title}" was successfully deleted!')
    return redirect(url_for('blog.index'))