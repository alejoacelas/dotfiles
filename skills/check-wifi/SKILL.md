---
name: check-wifi
description: Check the Wi-Fi connections, compare available internet links, or tell Alejo whether the connection is good enough for a video call on his Mac.
---

Run `call-check` on the Mac he is using. The source is `~/best/personal/projects/2027-01-01-call-check/call-check`. It probes connected physical IPv4 interfaces concurrently for one minute without switching or saturating links. Use `--default` for the system route when testing a VPN. Use `--history` for previous samples, `--label` for a known setup.

Lead with what to use and which alternatives went untested. Prefer stable samples with fewer simultaneous misses, then lower delay. These are small UDP probes, not a bandwidth test or a real call. Never infer a carrier from a gateway ID. Older results may reflect another location. Don't switch Wi-Fi during a check.

Start with `call-check --status` for the latest automatic samples and `call-check --networks` for local history. Only the current path is known to be present. Approximate IDs can rotate or collide. Use `--name "Tigo hotspot"` only when Alejo identifies the connection. A recent stable alternative is worth checking in the Wi-Fi menu, never assume it is still available.

For phone placement, keep the Mac fixed on the hotspot. Run `call-check --spot "desk" --seconds 30` once per position after Alejo moves the phone. Compare with `--spots` (same approximate network, last hour). Retest the best spot and the starting position. If local gateway replies deteriorate, keep the phone closer. If only internet replies deteriorate, try a different window. Never claim this measures cellular signal directly.
