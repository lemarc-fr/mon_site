import json
import os

from flask import Blueprint, render_template

# Blueprint for Satellite tracker (ISS + Hubble)
sat_bp = Blueprint(
    "sat",
    __name__,
    template_folder="../templates/sat_tracker",
    static_folder="../static/sat_tracker",
)

def load_sat_manifest():
    manifest_path = os.path.join(sat_bp.static_folder, 'webpack/manifest.json')
    with open(manifest_path) as f:
        return json.load(f)

@sat_bp.route("/")
def index():
    return render_template("index_sat.html",
                           manifest_sat=load_sat_manifest()
                           )
