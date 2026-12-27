@echo off
rem Delegated to .cmd for strict Windows NT ERRORLEVEL compliance
call "%~dp0start_dongle.cmd" %*
exit /b %ERRORLEVEL%
