# NovaTech VPN Lab

VPN de acesso remoto construída para estudo, atacada, corrigida e monitorada com o Wazuh. É a continuação do [NovaTech Enterprise SOC Lab](https://github.com/FabioSigF/NovaTech-Enterprise-SOC-Lab-com-Wazuh-main).

> ⚠️ A mini-VPN existe para mostrar como uma VPN funciona por dentro. Ela tem falhas propositais em cada etapa. **Não use em produção.**

## O que o projeto demonstra

1. **Construir:** uma mini-VPN em Python, do túnel sem proteção ao handshake autenticado.
2. **Atacar:** cada proteção é adicionada depois que o ataque correspondente funciona.
3. **Comparar:** as mesmas peças identificadas no WireGuard.
4. **Detectar e responder:** WireGuard como VPN da empresa, com Suricata e Wazuh.

## Situação

| Etapa | Conteúdo | Situação |
|---|---|---|
| 1 | Túnel sem criptografia: TUN, UDP, roteamento | Código pronto; validação na `vpn-gw` pendente |
| 2 | Criptografia autenticada e anti-replay | Planejada |
| 3 | Handshake e identidade por cliente | Planejada |
| 4 | Separação das redes e WireGuard na `vpn-gw` | Planejada |
| 5 | Wazuh, Suricata e cenários de ataque | Planejada |
| 6 | Cliente Windows e VPN não autorizada | Planejada |

## Como funciona

```mermaid
flowchart LR
    A[Aplicativo] --> K1[Kernel]
    K1 -->|rota 10.10.10.0/24| T1[TUN do cliente]
    T1 --> P1[mini-VPN]
    P1 -->|UDP 51820| P2[mini-VPN na vpn-gw]
    P2 --> T2[TUN do gateway]
    T2 --> K2[Kernel: ip_forward]
    K2 --> S[srv-app01]
```

## Executar

Exige Linux, root, Python 3.11 ou mais recente, `iproute` e `tcpdump`. A etapa 1 não usa bibliotecas externas.

```bash
sudo bash tests/integracao.sh     # monta o laboratório, testa o túnel e desmonta tudo
```

Para subir manualmente:

```bash
sudo bash scripts/lab-netns.sh subir
sudo ip netns exec mv-gw      python3 -m minivpn --config exemplos/servidor.toml
sudo ip netns exec mv-cliente python3 -m minivpn --config exemplos/cliente.toml   # outro terminal
sudo ip netns exec mv-cliente ping 10.10.10.30                                    # outro terminal
```

Testes de unidade, sem root: `python3 -m pytest` (exige o pacote `pytest`).

## Estrutura

| Caminho | Conteúdo |
|---|---|
| `minivpn/` | A mini-VPN: `tun.py` (interface), `protocolo.py` (cabeçalho), `no.py` (núcleo), `registro.py` (JSON) |
| `exemplos/` | Configuração do servidor e do cliente |
| `scripts/lab-netns.sh` | Três "máquinas" isoladas em uma VM |
| `ferramentas/minivpn.lua` | Faz o Wireshark entender o protocolo |
| `docs/` | [Arquitetura](docs/arquitetura.md), [protocolo](docs/protocolo.md), [modelo de ameaças](docs/modelo-ameacas.md), [cenários](docs/cenarios.md) e [diário](docs/diario.md) |

## Uso responsável

Os ataques deste repositório são executados somente em um laboratório próprio e isolado.
