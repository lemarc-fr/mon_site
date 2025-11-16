from flask import Blueprint, redirect

external_bp = Blueprint('external', __name__)
	
@external_bp.route('/Damien')
def damien():
    return redirect('https://damien.tokamac.com')

@external_bp.route('/Scrabble')
def scrabble():
    return redirect('https://scrabble.tokamac.com')

@external_bp.route('/Cours_python')
def cours_python():
    return redirect('https://bzalugas.github.io/cours_python/')