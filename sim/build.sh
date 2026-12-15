#!/bin/bash
# Builds out/hudsim: the real worker (src/*.c) against a simulated cluster (sim/sim_dsi.c), for the computer.
set -e
cd "$(dirname "$0")/.."
D="-Dopen=sim_open -Dunlink=sim_unlink -Drename=sim_rename -Dpthread_create=sim_pthread_create -Dclock_gettime=sim_clock_gettime"
mkdir -p out/sim
for f in shiftlight hud logic stages gate util sporthud bitmap tvhud mhud qnx; do clang -O1 -g -w $D -DHUDSIM -c src/$f.c -o out/sim/$f.o; done
clang -O1 -g -w -c sim/sim_dsi.c -o out/sim/sim_dsi.o
clang -O1 -g -w -c sim/sim_host.c -o out/sim/sim_host.o
clang -o out/hudsim out/sim/*.o -lpthread
echo "out/hudsim built"
