@echo off
rem Delegated to .cmd for strict Windows NT ERRORLEVEL compliance
set "CHIBI_BROWSER_FORM_AUTOMATION_ENABLED=1"
call "%~dp0start_chibi.cmd" %*
exit /b %ERRORLEVEL%
