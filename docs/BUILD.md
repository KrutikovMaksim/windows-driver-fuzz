# Сборка пользовательских целей и драйвера

Документ разделяет два набора инструментов: Clang/CMake для пользовательских
целей и EWDK/MSBuild для SYS. Сборка сама по себе драйвер не загружает.
Все команды выполняются из корня проекта, если отдельно не указано другое.

## Проверенное окружение

| Назначение | Использовано |
|---|---|
| Пользовательские цели | VS 2022 Community, Clang/LLVM 23.1.7, CMake 3.31.6-msvc6, Ninja |
| Python хоста | 3.13.3 x64 |
| Драйвер | EWDK 26100.6584, Build Tools 17.14.5, SDK/WDK build 26100 |
| Гостевой запуск готовых программ | Python 3.13.17 x64, EXE и DLL ASan |

Это зафиксированные версии эксперимента, а не утверждение о совместимости
со всеми выпусками инструментов. LLVM compiler-rt должен содержать libFuzzer,
ASan и profile runtime. LLVM-утилиты покрытия используются той же версии.

## Пользовательская сборка

На проверенном хосте x64-окружение включалось так, в PowerShell:

```powershell
& 'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\Tools\Launch-VsDevShell.ps1' -Arch amd64 -HostArch amd64 -SkipAutomaticLocation
$env:Path = "C:\Program Files\LLVM\bin;$env:Path"
```

Пути относятся к установленным Community и LLVM; для другой установки замените
их действительными путями. Проверка и сборка:

```powershell
.\scripts\setup\check-environment.ps1
cmake --fresh --preset asan-coverage
.\scripts\build\build-asan-coverage.ps1
.\scripts\run\run-tests.ps1 -Profile asan-coverage
python -m unittest discover -s tests/unit -p "test_*.py" -v
```

`--fresh` сбрасывает конфигурацию выбранного CMake build directory, но не удаляет
исходники и результаты испытаний. Используйте его при смене среды/компилятора,
а не перед каждым обычным запуском.

| Профиль | Возможности |
|---|---|
| regular | unit_tests, replay, ioctl_client без дополнительной инструментализации |
| coverage | LLVM source coverage и цель fuzz_protocol |
| asan-coverage | То же, дополнительно ASan в пользовательском коде |

Для других профилей предусмотрены `build-regular.ps1` и `build-coverage.ps1`.
`scripts/verify-local.cmd` — отдельная проверка обычной MSVC-сборки в
`build/local-msvc`; она не подтверждает работоспособность ASan или libFuzzer.

Ожидаемые файлы в build/asan-coverage: unit_tests.exe, replay.exe,
fuzz_protocol.exe, ioctl_client.exe и clang_rt.asan_dynamic-x86_64.dll.

## Сборка SYS через EWDK

В проведённом эксперименте EWDK размещён в отдельном ISO и подключён на хосте
как DVD E:. Для другого подключения буква может отличаться. После запуска
LaunchBuildEnv.cmd используйте открытое им окно CMD:

```cmd
cd /d "C:\Users\kruti\study\9sem\анализ рисков\windows-driver-fuzz-template"
msbuild src\driver\FuzzTemplate.vcxproj /p:Configuration=Debug /p:Platform=x64 /p:WindowsTargetPlatformVersion=10.0.26100.0
```

Путь после cd относится к фактическому рабочему каталогу. Проект собирает
driver.c и общий protocol.c, подключает Wdmsec.lib. Результат:
`build/driver/FuzzTemplate.sys` и PDB. Подпись при сборке выключена.
Получено 0 ошибок, 0 предупреждений. Это legacy non-PnP control-driver без INF:
сообщения о пропуске Inf2Cat/DrvCat для этого проекта ожидаемы.

Для установленного WDK есть `scripts/build/build-driver.ps1`. Он вызывает
MSBuild, но не задаёт версию SDK явно и не создаёт подпись. Проверенная выше
команда EWDK фиксирует версию напрямую.

## Перенос в VM

Скопируйте проект в локальную папку гостя, например C:\DriverFuzz. При обновлении
переносите новые версии скриптов отдельно: старая копия в госте сама не обновляется.
Для переносимого IOCTL-режима нужны Python, конфигурация, корпус, vm-скрипты,
готовые unit_tests.exe и ioctl_client.exe, DLL ASan и SYS. Для анализа аварий
сохраните также PDB. CMake cache с абсолютными путями хоста не переносим как
рабочую конфигурацию; IOCTL-режим запускает тестовый EXE напрямую.

Подпись и загрузка выполняются по [FUZZING.md](FUZZING.md). Пересборка SYS
меняет его содержимое и требует новой подписи и фиксации нового хеша.

## Типовые ошибки

| Симптом | Что проверить |
|---|---|
| clang не найден | PATH и фактическую установку LLVM |
| mainCRTStartup при пробной сборке | Окружение VS x64, соответствие библиотек, свежий CMake cache |
| libFuzzer не запускается, хотя EXE собран | Наличие DLL ASan именно выбранного Clang рядом с EXE |
| Скрипты запрещены PowerShell | Разрешение только для текущего процесса через Set-ExecutionPolicy |
| MSBuild не находит driver toolset | Запуск из EWDK либо установленный WDK и его расширение |
| warning о fopen | Предупреждение CRT, отличать от error и ненулевого exit code |

После ошибки сохраняйте полный текст первой ошибки и команду. Успешная
проверка наличия утилит ещё не доказывает успешную линковку всех специальных целей.
