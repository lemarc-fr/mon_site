from flask import Blueprint, request
from flask_login import login_required

admin_bp = Blueprint(
    'admin', __name__,
    template_folder="../templates/admin",
    static_folder="../static/admin"
)

@admin_bp.route('/ip')
@login_required
def show_ip():
    return f"Ton IP vue par Flask : {request.remote_addr}"