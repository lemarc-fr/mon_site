from flask import Blueprint, redirect

external_bp = Blueprint('external', __name__)
	
@external_bp.route('/Damien')
def damien():
    return redirect('https://damien.tokamac.com')

@external_bp.route('/Scrabble')
def scrabble():
    return redirect('https://scrabble.tokamac.com')

@external_bp.route('/Nasa')
def nasa():
    return redirect('https://nasa.tokamac.com')

@external_bp.route('/Maree_ile_tascon')
def maree_ile_tascon():
    return redirect('https://maree.tokamac.com')
