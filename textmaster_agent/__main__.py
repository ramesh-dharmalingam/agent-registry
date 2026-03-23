"""Run: python -m textmaster_agent"""
import uvicorn
from textmaster_agent.server import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8090)
