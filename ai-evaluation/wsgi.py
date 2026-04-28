import os
import sys

# Add project directory to Python path
project_dir = os.path.dirname(os.path.abspath(__file__))
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

# Set database path for PythonAnywhere (absolute path)
os.environ['EVAL_DB_PATH'] = os.path.join(project_dir, 'data', 'eval.db')

import database as db
db.init_db()

from app import app as application