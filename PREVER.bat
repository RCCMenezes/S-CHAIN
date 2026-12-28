@echo off
rem Refaz as previsoes e a avaliacao. Na primeira vez instala tambem o modelo Chronos (download grande).
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.11 -m venv .venv || goto erro
".venv\Scripts\python.exe" -c "import chronos, torch, pyarrow" 2>nul || ".venv\Scripts\python.exe" -m pip install -r requirements-previsao.txt || goto erro
".venv\Scripts\python.exe" gerar_previsoes.py || goto erro
".venv\Scripts\python.exe" avaliar.py || goto erro
echo Concluido. Reinicie o painel para ver as novas previsoes.
pause
exit /b 0
:erro
echo ERRO: ver a mensagem acima.
pause
exit /b 1
