@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if exist "runtime\python.exe" set "PY=runtime\python.exe"
if not exist "main.py" goto :badfolder

title Hand Gesture Recognition
echo 正在加载手势模型。按 1 至 4 切换模式，F 全屏，H 帮助，Q 退出。
"%PY%" -X utf8 -B main.py run --strict %*

set "RC=%errorlevel%"
if "%RC%"=="0" exit /b 0
echo.
echo 程序退出，错误码 %RC%。请查看上方提示或 logs 目录。
echo 如果提示摄像头不可用，请先关闭其它占用相机的软件，检查系统相机权限。
echo 原电脑如只允许管理员访问相机，可右键 run.bat 选择以管理员身份运行。
echo 如果提示缺少依赖，请完整解压 Win64 包，或按 README.md 配置源码环境。
pause
exit /b %RC%
:badfolder
echo 请先将整个压缩包解压到可写目录，再打开启动文件。
pause
exit /b 1
