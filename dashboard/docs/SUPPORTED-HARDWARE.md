# Supported hardware (dashboard 1.40.0)

## SUMMARY
Conuco runs on Linux or macOS with Python 3.9 or newer. Windows is never a target: the Setup form refuses it, and discovery fails a box that reports Windows.
Every box is read by discovery before anything is deployed to it (OS, CPU, memory, disk, network, FQDN). A box below the needs of its roles is warned on the Setup page, and you decide.

## ROLES AND MINIMUMS

| Role | CPU cores | Memory | Disk | What runs there |
|---|---|---|---|---|
| admin_console | 2 | 4 GB | 20 GB | The admin site (control plane) |
| prod | 4 | 8 GB | 40 GB | The prod site, day-to-day operations, handoffs |
| local_models | 8 | 32 GB | 100 GB | Ollama with your local models |

A box with several roles needs the sum of their memory and disk and the largest CPU count. Local models need the memory of every model you want loaded at the same time; with less, they load one at a time.

## TESTED PLATFORMS
- macOS on Apple silicon.
- Linux, Ubuntu 24.04, arm64 and x86_64.
- Any container host with Docker or Podman and compose.

## NOT SUPPORTED
- Windows, as a target for any role.
- Intel Macs for local models that need Apple silicon (MLX models).
- A NAS as the box for local models.
