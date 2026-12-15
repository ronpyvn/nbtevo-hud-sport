@echo off
setlocal
if "%HU%"=="" set HU=root@169.254.199.99
set SSHO=-o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 -o MACs=hmac-sha1,hmac-md5,hmac-sha2-256,hmac-sha2-512 -o KexAlgorithms=+diffie-hellman-group14-sha1,diffie-hellman-group1-sha1 -o Ciphers=+aes128-cbc,aes256-cbc,3des-cbc
set PICK=case $(uname -n) in hu-jacinto*) O='on -f hu-omap' ;; *) O= ;; esac;
set OUT=%~dp0hud-tool-result.txt
cd /d "%~dp0"
rem GO HUD BITMAP: tra lai worker va kieu ve cu da luu khi cai. Go mat khau root 1 lan.
echo.>> "%OUT%"
echo ===== %date% %time%  lenh: bo-hud-bitmap >> "%OUT%"
ssh %SSHO% %HU% "%PICK% $O /bin/ksh -c 'P=/var/opt/hmi/data/ID5/Plugins/ShiftLight; D=/var/opt/hudsport; [ -f $D/worker-truoc-bitmap.so ] || { echo khong co ban cu da luu; exit 1; }; rm -f $P/on; sleep 3; cp $D/worker-truoc-bitmap.so $P/shiftlight-worker.so.moi && chmod 755 $P/shiftlight-worker.so.moi && mv -f $P/shiftlight-worker.so.moi $P/shiftlight-worker.so && cp $D/worker-truoc-bitmap.so $D/hudsport-worker.so.moi && mv -f $D/hudsport-worker.so.moi $D/hudsport-worker.so; if [ -s $D/layout-truoc-bitmap ]; then cp $D/layout-truoc-bitmap $P/sport-layout; else rm -f $P/sport-layout; fi; rm -f $D/layout-truoc-bitmap $D/worker-truoc-bitmap.so; echo > $P/on; kill $(cat /dev/shmem/shiftlight.pid 2>/dev/null) 2>/dev/null; echo DA TRA LAI HUD CU, worker chay lai trong khoang 20 giay; ls -l $P/shiftlight-worker.so'" 2>&1 | powershell -NoProfile -Command "$input | Tee-Object -Append -FilePath '%OUT%'"
pause
