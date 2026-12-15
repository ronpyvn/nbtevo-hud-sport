# Research 2026-12-15: diagnostics and service functions from the NBT Evo itself (no ENET, OBD tool or ISTA)

Read only. Question from the owner: is there a repository that reads/clears faults and does service functions (CBS
reset, battery registration, wiper position, window/seat/camera/radar calibration, gearbox/DME/steering adaptation
resets, FRM short-circuit counter / light reactivation) from the head unit?

| Project | Faults | Service functions | How it reaches the units |
| --- | --- | --- | --- |
| NBTFoundry/nf-diagnostics (MPL-2.0) | Read + clear per unit (clear only standing still, 2nd confirmation): DME 0x12, DME2 0x13, EGS 0x18, VTG 0x19, DSC 0x29, ACSM 0x01, EPS 0x30, BDC/FEM 0x40 | None | Gateway, or the head unit's own link; needs NBT Manager + NBT App SDK, signed packages |
| FreZZZeR/nbtevo-diag + nbtevo-id6-apps (F30 335d N57) | 19 02 FF every module, clear 14 FF FF FF (`--commit`) | One actuation: xDrive temporary RWD (DSC 2E DBE1, interlocked) | HSFZ 6801 to the FEM gateway 0x10 from the head unit; Phase 0 runs on a laptop over ENET, the on-car apps later |
| inotbarnacle/iDriveDeck "Engine Fault Codes" | DME only, read + clear (verifies after) | None (tuning: map switching, flap) | HSFZ, MOST fallback for the DME |
| CalgonDD/Custom-ID6-Apps "MCodes", "MService" | Engine read + clear | MService edits the iDrive service-history entries (not a CBS reset) | On the head unit; installed over ENET |
| mygse/dds-owldrive-mg1 | All units (Bosch MG1 cars only) | not stated | not read (fetch limit) |

Finding: no public NBT Evo project does the service functions asked for. The transport exists (the head unit reaches
every module through the FEM gateway over HSFZ, no cable), but those functions are per-ECU routines and writes
(31 01 xxxx, 2E, often SecurityAccess) defined in BMW's SGBD/ISTA data, with interlocks and real risk (a failed
adaptation or calibration can leave a module unusable). Fault read/clear is covered by nf-diagnostics.
