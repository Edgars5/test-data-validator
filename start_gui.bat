@echo off
cd /d "%~dp0"
call venv\Scripts\activate
start "" msedge --app=http://localhost:8501
python -m streamlit run gui.py --server.headless true --server.address localhost --server.port 8501 --browser.gatherUsageStats false
pause