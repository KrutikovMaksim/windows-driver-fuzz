@echo off
for /f "usebackq tokens=*" %%i in (`"%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe" -latest -property installationPath`) do set "FUZZ_VS=%%i"
if not defined FUZZ_VS exit /b 1
call "%FUZZ_VS%\Common7\Tools\VsDevCmd.bat" -arch=x64 -host_arch=x64
if errorlevel 1 exit /b 1
cmake -S "%~dp0.." -B "%~dp0..\build\local-msvc" -G Ninja -DCMAKE_C_COMPILER=cl -DCMAKE_BUILD_TYPE=Debug
if errorlevel 1 exit /b 1
cmake --build "%~dp0..\build\local-msvc"
if errorlevel 1 exit /b 1
ctest --test-dir "%~dp0..\build\local-msvc" --output-on-failure
exit /b %errorlevel%
