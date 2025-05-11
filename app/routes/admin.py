from flask import Blueprint, current_app, render_template
import os

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin/log')
def view_log():
    log_path = current_app.config['DRIVE_LOG_FILE']

    if not os.path.exists(log_path):
        logs = ["Aucun log disponible."]
    else:
        with open(log_path, 'r', encoding='utf-8') as f:
            logs = f.readlines()[-300:]  # on limite à 300 dernières lignes

    return render_template("admin_log.html", logs=logs)
