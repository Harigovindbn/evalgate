@echo off
REM Relaunch minimised so the long model run is not in the way (progress goes to demo_log.txt).
if not "%~1"=="min" (start "evalgate demo" /min cmd /c ""%~f0" min" & exit /b)
REM Runs the full demo on a local model (free). Needs Python 3.10+ and Ollama (ollama.com).
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set LOG=%~dp0demo_log.txt
echo [%date% %time%] evalgate demo > "%LOG%"

if not exist .venv (python -m venv .venv >> "%LOG%" 2>&1)
.venv\Scripts\python.exe -m pip install -q -e ".[dev]" >> "%LOG%" 2>&1

echo --- ollama >> "%LOG%"
ollama pull llama3.2:3b >> "%LOG%" 2>&1

echo --- unit tests >> "%LOG%"
.venv\Scripts\python.exe -m pytest -q >> "%LOG%" 2>&1

cd examples\ticket_triage
echo --- judge calibration: one call for the whole checklist >> "%LOG%"
..\..\.venv\Scripts\python.exe -m evalgate calibrate judge_calibration.yaml --mode checklist --out runs\calibration_checklist.json >> "%LOG%" 2>&1
echo --- judge calibration: one call per criterion >> "%LOG%"
..\..\.venv\Scripts\python.exe -m evalgate calibrate judge_calibration.yaml --mode per_criterion --out runs\calibration.json >> "%LOG%" 2>&1

echo --- gate v1 vs v2 >> "%LOG%"
..\..\.venv\Scripts\python.exe -m evalgate gate evalgate.yaml --baseline prompts/v1.txt --candidate prompts/v2.txt --calibration runs\calibration.json --out-dir runs\v2 >> "%LOG%" 2>&1
echo gate exit code %ERRORLEVEL% >> "%LOG%"

echo --- gate v1 vs v3 >> "%LOG%"
..\..\.venv\Scripts\python.exe -m evalgate gate evalgate.yaml --baseline prompts/v1.txt --candidate prompts/v3.txt --calibration runs\calibration.json --out-dir runs\v3 >> "%LOG%" 2>&1
echo gate v3 exit code %ERRORLEVEL% >> "%LOG%"

echo --- gate v1 vs v4 >> "%LOG%"
..\..\.venv\Scripts\python.exe -m evalgate gate evalgate.yaml --baseline prompts/v1.txt --candidate prompts/v4.txt --calibration runs\calibration.json --out-dir runs\v4 >> "%LOG%" 2>&1
echo gate v4 exit code %ERRORLEVEL% >> "%LOG%"

echo --- gate v1 vs v5 >> "%LOG%"
..\..\.venv\Scripts\python.exe -m evalgate gate evalgate.yaml --baseline prompts/v1.txt --candidate prompts/v5.txt --calibration runs\calibration.json --out-dir runs\v5 >> "%LOG%" 2>&1
echo gate v5 exit code %ERRORLEVEL% >> "%LOG%"
echo [%date% %time%] finished >> "%LOG%"
start "" runs\v5\report.html
endlocal
