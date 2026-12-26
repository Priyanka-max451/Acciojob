"""Loopback test server with deterministic service hours, for CI only."""

from datetime import time

import uvicorn

import catalogue

if __name__ == "__main__":
    catalogue.local_time = lambda: time(19)
    uvicorn.run("api:app", host="127.0.0.1", port=8000, access_log=False)
