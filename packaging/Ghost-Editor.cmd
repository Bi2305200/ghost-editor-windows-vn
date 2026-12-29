@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
python -X utf8 "%USERPROFILE%\.claude\skills\ghost-editor\windows\ghost.py" --open %*
pause
