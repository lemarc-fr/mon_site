import os, sys

class Config:
    DEBUG = False
    SECRET_KEY = 'changeme'
    LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    NASA_API_KEY = "hLOnJacEmtT5XDcFpPsffWa8hoAir2BJqjHrUToC"
    Blog_database = os.path.join(os.path.dirname(__file__), 'instance', 'database_blog.db')
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{Blog_database}"
