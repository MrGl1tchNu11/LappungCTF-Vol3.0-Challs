# OpenVPN + DNS + firewall (per-team isolation)

Deploy-time setup (ORGANIZER §5). Each team gets a VPN profile that can reach
**only its own** nginx, and resolves `*.lappungbank.my.id` to that nginx. These
files can't be tested in the build sandbox; run them on the Linux event host.

## 1. Server (`/etc/openvpn/server/lappung.conf`)
```
port 1194
proto udp
dev tun
topology subnet
server 10.8.0.0 255.255.0.0        # team NN clients land in 10.8.NN.0/24 via ccd
client-config-dir /etc/openvpn/ccd
# client-to-client is OFF (default): teams never see each other
push "dhcp-option DNS 10.8.0.1"    # dnsmasq below
keepalive 10 60
cipher AES-256-GCM
ca ca.crt ; cert server.crt ; key server.key ; dh dh.pem ; tls-auth ta.key 0
persist-key ; persist-tun
user nobody ; group nogroup
```
Per team, pin the client subnet in `ccd/team<NN>` (CN = `team<NN>`):
```
ifconfig-push 10.8.<NN>.2 255.255.0.0
```

## 2. Per-team client profile
Generate with easy-rsa, one CN per team, then bundle `team-<NN>.ovpn`
(inline `<ca>`, `<cert>`, `<key>`, `<tls-auth>`, `remote <vpn-host> 1194 udp`).
Hand each team only its own `.ovpn`.

## 3. DNS (dnsmasq on the VPN host, 10.8.0.1)
Resolve every lab host to the **requesting team's** nginx. Simplest: one
dnsmasq instance per team bound to that team's subnet, or tag by subnet:
```
# /etc/dnsmasq.d/lappung-team<NN>.conf  (one per team, or use --listen-address per subnet)
address=/lappungbank.my.id/10.13.<NN>.2     # that team's nginx container IP (or host)
```
If all teams share one resolver, split by interface/subnet so each gets its own
A record. The hostnames are identical for everyone; only the IP differs.

## 4. Firewall (iptables on the VPN/host)
Team NN (10.8.NN.0/24) may reach only its nginx (ports 80/443/8443); drop the rest.
```
# allow team NN -> its nginx
iptables -A FORWARD -s 10.8.<NN>.0/24 -d 10.13.<NN>.2 -p tcp -m multiport --dports 80,443,8443 -j ACCEPT
# block cross-team and everything else from VPN clients
iptables -A FORWARD -s 10.8.0.0/16 -j DROP
```
App containers already have no egress (compose `internal` network), so even RCE
or SSRF inside a team cannot reach the internet or another team.

## 5. Checklist
- [ ] `client-to-client` stays off
- [ ] each `.ovpn` tested: resolves `ib.lappungbank.my.id`, reaches only own nginx
- [ ] cross-team request blocked (verify from team A to team B nginx IP)
- [ ] nginx logs persist across `reset_team.sh`
