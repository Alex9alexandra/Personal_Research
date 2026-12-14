#!/usr/bin/env bash
# E3b: the client's CAFE address changes (10.10.0.10 -> 10.10.0.11) while the tunnel is up. Configs W, O, I.
#run from vpn_wifi_lab_files: bash scripts/experiments/run_e3b.sh
set -uo pipefail
source scripts/experiments/lib.sh
WAIT=${WAIT:-90}          # long enough for OpenVPN's default 60 s restart
TOTAL=$((WAIT + 30))
OUT=results/e3b/$(date +%Y%m%d_%H%M); mkdir -p "$OUT"

CHANGE=$(cat <<'EOF'
#!/bin/sh
IF=$(ip -o -4 addr show | grep -F ' 10.10.0.10/' | awk '{print $2}')
[ -z "$IF" ] && { echo "no CAFE address found"; exit 1; }
echo "iface=$IF"
sysctl -qw net.ipv4.conf.$IF.promote_secondaries=1
date +%s.%N > /tmp/e3b_event.txt
ip addr add 10.10.0.11/24 dev $IF
ip addr del 10.10.0.10/24 dev $IF
EOF
)
RESTORE=$(cat <<'EOF'
#!/bin/sh
IF=$(ip -o -4 addr show | grep -F ' 10.10.0.11/' | awk '{print $2}')
[ -n "$IF" ] && { ip addr add 10.10.0.10/24 dev $IF; ip addr del 10.10.0.11/24 dev $IF; }
true
EOF
)

vm attacker "sudo systemctl stop e1cap e3cap e3bcap 2>/dev/null; sudo rm -rf /tmp/e3b; sudo mkdir -p /tmp/e3b; sudo chmod 777 /tmp/e3b" >/dev/null
put client /tmp/e3b_change.sh "$CHANGE"
put client /tmp/e3b_restore.sh "$RESTORE"
tunnel_down

for cfg in ${CFGS:-W O I}; do
  echo "== $cfg =="
  tunnel_up $cfg; sleep 5
  vagrant ssh attacker -c "sudo systemd-run --quiet --collect --unit=e3bcap tcpdump -i eth1 -nn -U -w /tmp/e3b/$cfg.pcap host 10.10.0.10 or host 10.10.0.11" >/dev/null 2>&1
  vagrant ssh client -c "sudo systemd-run --quiet --collect --unit=e3bprobe sh -c 'ping -D -O -i 0.2 -w $TOTAL 1.1.1.1 > /tmp/probe_$cfg.txt 2>&1'" >/dev/null 2>&1
  sleep 10
  echo "  changing client address"
  vm client "sudo sh /tmp/e3b_change.sh"
  sleep $WAIT
  vm attacker "sudo systemctl stop e3bcap" >/dev/null
  vm client "sudo systemctl stop e3bprobe; true" >/dev/null
  vm client "cat /tmp/probe_$cfg.txt" > "$OUT/probe_$cfg.txt"
  vm client "cat /tmp/e3b_event.txt" > "$OUT/event_$cfg.txt"
  vm client "sudo sh /tmp/e3b_restore.sh" >/dev/null
  tunnel_down
done

put attacker /tmp/e3_leaks.py "$(cat scripts/analysis/e3_leaks.py)"
vm attacker "sudo python3 /tmp/e3_leaks.py /tmp/e3b" > "$OUT/leaks.csv"
python scripts/analysis/e3b_probe.py "$OUT" | tee "$OUT/summary.txt"
echo "--- leaks.csv (cfg,leaked_packets,exposure_s,destinations) ---"; cat "$OUT/leaks.csv"