#!/usr/bin/env python3
"""Start the server."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from apps.api.server import app
import uvicorn

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
