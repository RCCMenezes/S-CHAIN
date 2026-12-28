@echo off
rem Abre o painel. Na primeira vez cria o ambiente Python (.venv) e instala as bibliotecas do painel.
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv || goto erro
".venv\Scripts\python.exe" -c "import dash, plotly, pandas, pyarrow" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto erro
echo Painel em http://127.0.0.1:8067 (demora alguns segundos). Para parar, feche esta janela.
start "" /b cmd /c "timeout /t 12 >nul & start http://127.0.0.1:8067/"
".venv\Scripts\python.exe" app.py
if not errorlevel 1 exit /b 0
:erro
echo ERRO: ver a mensagem acima.
pause
exit /b 1
