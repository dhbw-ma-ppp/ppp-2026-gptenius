"""Local development"""

from main import app
from routes.home import router as home_router
from stats import router as stats_router

# Extend the shared application without editing main.py.
app.include_router(home_router)
app.include_router(stats_router)
