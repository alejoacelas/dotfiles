---
name: check-wifi
description: Check the Wi-Fi connections, compare available internet links, or tell Alejo whether the connection is good enough for a video call on his Mac.
---

Run `call-check` on the Mac he is using. The source is `~/best/personal/projects/2027-01-01-call-check/call-check`. It probes connected physical IPv4 interfaces concurrently for one minute without switching or saturating links. Use `--default` for the system route when testing a VPN. Use `--history` for previous samples, `--label` for a known setup.

Lead with what to use and which alternatives went untested. Prefer stable samples with fewer simultaneous misses, then lower delay. These are small UDP probes, not a bandwidth test or a real call. Never infer a carrier from a gateway ID. Older results may reflect another location. Don't switch Wi-Fi during a check.
