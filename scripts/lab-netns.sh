#!/usr/bin/env bash
# Laboratório em uma VM só: três "máquinas" feitas com network namespaces.
#
#   mv-cliente (.50) -- 192.168.56.0/24 -- (.60) mv-gw (.60) -- 10.10.10.0/24 -- (.30) mv-interno
#
# Os IPs são os da arquitetura final. Eles existem só dentro dos namespaces e
# não conflitam com as redes reais.
set -euo pipefail

[[ $EUID -eq 0 ]] || { echo "Execute como root."; exit 1; }

descer() {
    for ns in mv-cliente mv-gw mv-interno; do
        if ip netns list | grep -qw "$ns"; then
            ip netns pids "$ns" | xargs -r kill 2>/dev/null || true
            ip netns del "$ns"
        fi
    done
}

subir() {
    descer
    for ns in mv-cliente mv-gw mv-interno; do
        ip netns add "$ns"
        ip -n "$ns" link set lo up
    done

    # Cada par veth é um cabo virtual com uma ponta em cada namespace.
    ip link add ext0 netns mv-cliente type veth peer name ext0 netns mv-gw
    ip link add int0 netns mv-gw type veth peer name int0 netns mv-interno

    ip -n mv-cliente addr add 192.168.56.50/24 dev ext0
    ip -n mv-gw      addr add 192.168.56.60/24 dev ext0
    ip -n mv-gw      addr add 10.10.10.60/24   dev int0
    ip -n mv-interno addr add 10.10.10.30/24   dev int0

    ip -n mv-cliente link set ext0 up
    ip -n mv-gw      link set ext0 up
    ip -n mv-gw      link set int0 up
    ip -n mv-interno link set int0 up

    # Sem isto, o gateway recebe os pacotes do túnel e não os repassa.
    ip netns exec mv-gw sysctl -qw net.ipv4.ip_forward=1
    # Rota de volta: sem ela, o servidor interno recebe e não sabe responder.
    ip -n mv-interno route add 10.50.50.0/24 via 10.10.10.60
    echo "Laboratório pronto. O cliente ainda NÃO alcança 10.10.10.30: falta o túnel."
}

case "${1:-}" in
    subir)  subir ;;
    descer) descer; echo "Laboratório removido." ;;
    *)      echo "Uso: $0 subir|descer"; exit 1 ;;
esac
