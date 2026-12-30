@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if exist "runtime\python.exe" set "PY=runtime\python.exe"
if not exist "main.py" goto :badfolder

title Gesture Collection
echo 每次最多自动采集 200 条新样本。请先摆好手势，再按空格开始或暂停采集。
echo 1 张开手掌    2 点赞    3 食指指向    4 OK    5 握拳    6 剪刀手
choice /c 123456Q /n /m "请选择手势编号，按 Q 退出 "
if errorlevel 7 exit /b 0
if errorlevel 6 (set "LABEL=victory") else if errorlevel 5 (set "LABEL=fist") else if errorlevel 4 (set "LABEL=ok") else if errorlevel 3 (set "LABEL=pointing") else if errorlevel 2 (set "LABEL=thumb_up") else (set "LABEL=open_palm")
"%PY%" -X utf8 -B main.py collect --subject me --label "%LABEL%"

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
