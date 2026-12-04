"""Local development"""

from main import app
from routes.home import router as home_router

# Extend the shared application without editing main.py.
app.include_router(home_router)
