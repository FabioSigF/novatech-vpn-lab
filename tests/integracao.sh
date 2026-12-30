#!/usr/bin/env bash
# Teste de ponta a ponta com interfaces reais. Exige root, tcpdump e curl.
set -uo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d); falhas=0
ok()   { if eval "$2" >/dev/null 2>&1; then echo "OK     $1"; else echo "FALHOU $1"; falhas=$((falhas+1)); fi; }
fim()  { bash scripts/lab-netns.sh descer >/dev/null; rm -rf "$T"; }
trap fim EXIT

bash scripts/lab-netns.sh subir >/dev/null
echo "usuario=maria.silva senha=Ficticia-123" > "$T/index.html"
ip netns exec mv-interno python3 -m http.server 80 --directory "$T" >/dev/null 2>&1 &
NC="ip netns exec mv-cliente"
sleep 1
ok "sem o túnel, o cliente não alcança a rede interna" "! $NC ping -c1 -W1 10.10.10.30"

ip netns exec mv-gw tcpdump -Z root -U -i ext0 -w "$T/ext.pcap" >/dev/null 2>&1 &
ip netns exec mv-gw python3 -m minivpn --config exemplos/servidor.toml --log "$T/gw.json" 2>/dev/null & GW=$!
sleep 1
$NC python3 -m minivpn --config exemplos/cliente.toml --log "$T/cli.json" 2>/dev/null &
sleep 2
ok "ping até o gateway pelo túnel"          "$NC ping -c2 -W2 10.50.50.1"
ok "ping até o servidor interno pelo túnel" "$NC ping -c2 -W2 10.10.10.30"
ok "página interna abre pelo túnel"         "$NC curl -sf -m5 http://10.10.10.30/ | grep -q maria"
ok "pacote de 1420 bytes passa inteiro"     "$NC ping -c1 -W2 -M do -s 1392 10.10.10.30"
ok "pacote de 1421 bytes é recusado"        "! $NC ping -c1 -W2 -M do -s 1393 10.10.10.30"
sleep 1
ok "a senha aparece em texto claro na rede externa" "grep -aq Ficticia-123 $T/ext.pcap"
ok "gateway registrou par_conectado em JSON" "grep par_conectado $T/gw.json | python3 -m json.tool"
kill -INT "$GW"; sleep 2
ok "gateway encerra limpo e remove a TUN"   "grep -q tunel_encerrado $T/gw.json && ! ip -n mv-gw link show minivpn0"
[[ -n "${GUARDAR:-}" ]] && cp "$T/ext.pcap" "$T/gw.json" "$GUARDAR/"
echo; [[ $falhas -eq 0 ]] && echo "Tudo certo." || { echo "$falhas falha(s)."; exit 1; }
