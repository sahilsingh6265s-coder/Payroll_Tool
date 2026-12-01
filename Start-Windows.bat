@echo off
setlocal
cd /d "%~dp0reconciliation"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto :failed
)
set "app_python=.venv\Scripts\python.exe"
"%app_python%" -m pip install -r requirements.txt || goto :failed
"%app_python%" manage.py migrate || goto :failed
"%app_python%" manage.py shell -c "from django.contrib.auth import get_user_model; import sys; sys.exit(0 if get_user_model().objects.filter(is_staff=True,is_active=True).exists() else 1)"
if errorlevel 1 (
  echo Create your local supervisor login.
  "%app_python%" manage.py createsuperuser || goto :failed
)
echo Open http://127.0.0.1:8000/ and sign in.
"%app_python%" manage.py runserver 127.0.0.1:8000 --noreload
exit /b %errorlevel%
:failed
echo Setup stopped. Read the error above and START-HERE.md.
pause
exit /b 1
