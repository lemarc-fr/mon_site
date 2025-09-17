from flask import Blueprint, render_template, redirect, url_for, send_from_directory, request, Response
import markdown
import os

main_bp = Blueprint('main', __name__)

@main_bp.app_context_processor
def dynamic_endpoints():
    from flask import current_app
    excluded_routes = {'/drive_download',
                       '/Damien/<path:filename>',
                       '/admin/log',
                       '/admin/ip',
                       '/whatsapp_export/<path:filename>',
                       '/whatsapp/stats/<nom>','/sitemap.xml','/ads.txt','/robots.txt'}
    route_names = {
        "/": "Accueil",
        "/about": "À propos",
        "/cours_python": "Cours Python",
        "/drive": "Drive"
    }
    routes = [
        {"url": rule.rule, "name": route_names.get(rule.rule, rule.rule.strip("/").replace("_", " ").capitalize())}
        for rule in current_app.url_map.iter_rules()
        if "GET" in rule.methods and not rule.rule.startswith("/static") and rule.rule not in excluded_routes and rule.endpoint != 'static' and (not rule.rule.startswith("/blog") or rule.rule == "/blog") and (not rule.rule.startswith("/drive") or rule.rule == "/drive") and (not rule.rule.startswith("/whatsapp") or rule.rule == "/whatsapp")
    ]
    return dict(routes=routes)


@main_bp.app_template_filter('file_icon_class')
def file_icon_class(filename):
    ext = os.path.splitext(filename)[1].lower()
    return {
        '.txt': 'fa-file-alt',
        '.pdf': 'fa-file-pdf',
        '.doc': 'fa-file-word',
        '.docx': 'fa-file-word',
        '.xls': 'fa-file-excel',
        '.xlsx': 'fa-file-excel',
        '.png': 'fa-file-image',
        '.jpg': 'fa-file-image',
        '.jpeg': 'fa-file-image',
        '.gif': 'fa-file-image',
        '.mp4': 'fa-file-video',
        '.avi': 'fa-file-video',
        '.mkv': 'fa-file-video',
        '.mp3': 'fa-file-audio',
        '.zip': 'fa-file-archive',
        '.rar': 'fa-file-archive',
        '.csv': 'fa-file-csv',
        '.py': 'fa-file-code',
        '.js': 'fa-file-code',
        '.cpp': 'fa-file-code',
        '.html': 'fa-file-code',
        '.sqlite': 'fa-database',
        '.db': 'fa-database',
    }.get(ext, 'fa-file')

@main_bp.app_errorhandler(401)
def page_forbidden(e):
    return render_template('401.html'), 401

@main_bp.app_errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@main_bp.route("/")
def index():
    return redirect(url_for('blog.index'))

@main_bp.route('/about')
def about():
    with open("app/templates/about.md", "r", encoding='utf-8') as f:
        content = markdown.markdown(f.read())
    return render_template("about.html", content=content)

@main_bp.route('/cours_python/')
def cours():
    return render_template("cours_python.html")

@main_bp.route('/ads.txt')
def ads():
    return send_from_directory('static', 'ads.txt')
    
@main_bp.route('/robots.txt')
def robots():
    domain = request.host
    content = render_template('robots.txt.j2', domain=domain)
    return Response(content, mimetype='text/plain')
    
@main_bp.route('/sitemap.xml')
def sitemap():
    domain = request.host
    return Response(render_template('sitemap.xml.j2', domain=domain), mimetype='application/xml')
