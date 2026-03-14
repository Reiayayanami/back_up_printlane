import os
from config import TEMP_FOLDER

def prepare_temp():
    if not os.path.exists(TEMP_FOLDER):
        os.makedirs(TEMP_FOLDER)

def cleanup_temp():
    for file in os.listdir(TEMP_FOLDER):
        os.remove(os.path.join(TEMP_FOLDER,file))