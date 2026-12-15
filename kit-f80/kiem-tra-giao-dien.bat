@echo off
setlocal
if "%HU%"=="" set HU=root@169.254.199.99
set SSHO=-o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 -o MACs=hmac-sha1,hmac-md5,hmac-sha2-256,hmac-sha2-512 -o KexAlgorithms=+diffie-hellman-group14-sha1,diffie-hellman-group1-sha1 -o Ciphers=+aes128-cbc,aes256-cbc,3des-cbc
set PICK=case $(uname -n) in hu-jacinto*) O='on -f hu-omap' ;; *) O= ;; esac;
set OUT=%~dp0hud-tool-result.txt
cd /d "%~dp0"
rem KIEM TRA GIAO DIEN: worker nao dang chay (ban 12/12 = 264476 byte), file chon giao dien, du lieu nhiet do, events.
rem Chi doc, khong thay doi gi. Ket qua ghi vao hud-tool-result.txt. Go mat khau root 1 lan.
echo.>> "%OUT%"
echo ===== %date% %time%  lenh: kiem-tra-giao-dien >> "%OUT%"
ssh %SSHO% %HU% "%PICK% $O /bin/ksh -c 'P=/var/opt/hmi/data/ID5/Plugins/ShiftLight; D=/var/opt/hudsport; echo == worker, ban moi 264968 byte; ls -l $P/shiftlight-worker.so $D/hudsport-worker-bitmap.so $D/hudsport-worker.so $P/libShiftLight.so 2>&1; echo == chon: style=$(cat $P/sport-style 2>&1) temps=$(cat $P/sport-temps 2>&1) tyres=$(cat $P/sport-tyres 2>&1) layout=$(cat $P/sport-layout 2>&1) tx=$(cat $P/sport-tx 2>&1) on=$([ -f $P/on ] && echo co || echo KHONG); echo == worker chay: pid $(cat /dev/shmem/shiftlight.pid 2>&1); pidin -p $(cat /dev/shmem/shiftlight.pid 2>/dev/null) 2>&1; echo == carplay advanced; ls -d /var/opt/hmi/data/rw/carplaymenu /var/opt/hmi/data/ID5/Plugins/CarPlayMenu* 2>&1; cat /dev/shmem/carplaymenu-routeguidance /var/iap/pps/routeguidance 2>&1; echo == car; cat /dev/shmem/shiftlight-car 2>&1; echo == plugin log; tail -n 15 /dev/shmem/shiftlight-plugin.log 2>&1; echo == worker log; tail -n 12 /dev/shmem/shiftlight.log 2>&1; echo == events; tail -n 20 $P/events.log 2>&1'" 2>&1 | powershell -NoProfile -Command "$input | Tee-Object -Append -FilePath '%OUT%'"
echo.
echo Xong. Bao Claude "kiem tra log".
pause
