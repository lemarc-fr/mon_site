import os

class Config:
    DEBUG = False
    SECRET_KEY = 'changeme'
    LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
    DRIVE_LOG_FILE = os.path.join(LOG_DIR, 'drive.log')