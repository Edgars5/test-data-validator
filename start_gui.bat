@echo off
cd /d "%~dp0"
if not exist venv (
    echo First start: creating environment...
    py -3.13 -m venv venv
    call venv\Scripts\activate
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate
)
start "" msedge --app=http://localhost:8501
python -m streamlit run gui.py --server.headless true --server.address localhost --server.port 8501 --browser.gatherUsageStats false
pause