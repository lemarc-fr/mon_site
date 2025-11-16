from flask import Blueprint, current_app, render_template, request
import os
import re
from collections import Counter
from datetime import datetime

admin_bp = Blueprint(
    'admin', __name__,
    template_folder="../templates/admin",
    static_folder="../static/admin"
)
log_line_re = re.compile(
    r'(?P<datetime>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),\d+ - (?P<level>[A-Z]+) - \[(?P<ip>[\d.]+)\] (?P<action>.+?): (?P<path>.+)'
)

@admin_bp.route('/log')
def view_log():
    log_path = str(current_app.config['DRIVE_LOG_FILE']) + 'drive.log'
    table_data = []
    downloads = []
    ip_counter = Counter()
    file_counter = Counter()

    if os.path.exists(log_path):
        with open(log_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        for line in lines:
            match = log_line_re.search(line)
            if match:
                dt = match.group('datetime')
                ip = match.group('ip')
                action = match.group('action').strip()
                path = match.group('path').strip()
                

                if "Téléchargement" in action:
                    table_data.append(dict(datetime=dt, ip=ip, action=action, path=path))
                    downloads.append(path)
                    ip_counter[ip] += 1
                    file_counter[path] += 1

    top_files = file_counter.most_common(5)
    top_ips = ip_counter.most_common(5)

    return render_template(
        "admin_log.html",
        table_data=table_data[::-1],  # afficher les plus récents en haut
        top_files=top_files,
        top_ips=top_ips,
    )

@admin_bp.route('/ip')
def show_ip():
    return f"Ton IP vue par Flask : {request.remote_addr}"