#!/usr/bin/env bash
vagrant ssh client -c "sudo ip route replace 10.20.0.0/24 via 10.10.0.254 dev eth1; sudo ip route replace default via 10.10.0.254 dev eth1 metric 50"
vagrant ssh vpnserver -c "sudo ip route replace 10.10.0.0/24 via 10.20.0.254 dev eth1; sudo ip route replace default via 10.20.0.254 dev eth1 metric 50"