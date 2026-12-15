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

## Addendum (owner: "someone has done it")

- **CalgonDD/Custom-ID6-Apps v1.8.6 (2026-12-12): MService "Service status" + CBS reset.** Lists every CBS item the
  cluster reports and resets one item to BMW's default: `2E 10 01 01 <id> 64 1F 80 00 0F FF <m> <y> FF 00` to the
  module holding it, CBS version 5/6 read from the module's own `22 F1 50`, refusal reason from `22 10 02`, "Done" only
  when a re-read `22 10 01` shows the reset; over HSFZ or the MOST tunnel, under the shared diagnostics lease, from a
  worker process (never inside iDrive). Bytes taken from BMW's compiled jobs (private files, not in the repo). The
  project's apps are tested on an F22 M240i, NBTevo_V20153I.
- Same project, MCodes: DME fault memory (14 FF FF FF) and info memory (31 01 0F 06).
- Still nothing public for battery registration, wiper service position, window/seat/camera/radar calibration,
  EGS/DME/EPS adaptation resets or FRM short-circuit counter / light reactivation from the head unit. The method the
  CBS reset uses (job bytes from BMW's SGBD, sent from a worker over HSFZ/MOST, read back) is the way to add them, one by
  one; nbtevo-diag already reads an EDIABAS .prg into a job/DID catalogue (`nbtevo-diag sgbd FILE.prg --params`).
