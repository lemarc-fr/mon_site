import os

class Config:
    DEBUG = False
    SECRET_KEY = 'changeme'
    Blog_database = '/home/Marc/Developpement/Web/mon_site/app/instance/database_blog.db'
    LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    DRIVE_LOG_FILE = os.path.join(LOG_DIR, 'drive.log')
    SQLALCHEMY_DATABASE_URI = "sqlite:////home/Marc/Developpement/Web/mon_site/app/instance/database_blog.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    NASA_API_KEY = "hLOnJacEmtT5XDcFpPsffWa8hoAir2BJqjHrUToC"