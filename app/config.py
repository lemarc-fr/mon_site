import os

basedir = os.path.abspath(os.path.dirname(__file__))
os.makedirs(os.path.join(os.path.dirname(__file__), "instance"), exist_ok=True)

class Config:
    DEBUG = False
    SECRET_KEY = 'secret-key'
    NASA_API_KEY = "hLOnJacEmtT5XDcFpPsffWa8hoAir2BJqjHrUToC"
    LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(basedir, 'instance', 'app.db')
