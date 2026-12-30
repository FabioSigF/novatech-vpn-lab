# Arquitetura

## Etapas 1 a 3: tudo na vpn-gw

Cada "máquina" é um *network namespace*, com interfaces, rotas e firewall próprios. Os IPs são os da arquitetura final.

```
mv-cliente ── 192.168.56.0/24 ── mv-gw ── 10.10.10.0/24 ── mv-interno
   .50                         .60   .60                      .30
   └────── túnel 10.50.50.0/24 ──┘
  10.50.50.50               10.50.50.1
```

## Etapas 4 a 6: máquinas reais

```
 REDE EXTERNA 192.168.56.0/24              REDE INTERNA 10.10.10.0/24
 Windows .20 ──┐                          ┌── wazuh-server .10
               ├── .60 [ vpn-gw ] .60 ────┤
 Kali .50 ─────┘   túnel 10.50.50.0/24    └── srv-app01 .30
```

### Rotas

| Onde | Destino | Via |
|---|---|---|
| srv-app01 e wazuh-server | `10.50.50.0/24` | `10.10.10.60` |
| wazuh-server | `192.168.56.0/24` | `10.10.10.60` |
| Windows, fora do túnel | `10.10.10.10` | `192.168.56.60` |
| Clientes, pelo túnel | `10.10.10.30` | interface da VPN |

### Firewall da vpn-gw

Tudo que não está na tabela é bloqueado e registrado.

| Origem | Destino | Libera |
|---|---|---|
| Rede externa | vpn-gw | 51820/UDP |
| Windows | wazuh-server | 1514/TCP e 123/UDP |
| Cliente VPN autorizado | srv-app01 | Portas da ACL dele |
| vpn-gw | wazuh-server | 1514/TCP; 1515/TCP só no registro |
| `10.10.10.1` (administração) | vpn-gw | 22/TCP |

## Decisões

| Decisão | Alternativa | Motivo |
|---|---|---|
| Mini-VPN em Python | Go | Linguagem que o autor domina. Desempenho não importa no estudo |
| WireGuard nos cenários de SOC | Usar a mini-VPN | Espelha o que empresas usam |
| Namespaces nas etapas 1 a 3 | Várias VMs | Cabe em 2 GB de RAM e não mexe no laboratório existente |
| Roteamento na vpn-gw | NAT | Com NAT, todos os clientes teriam o mesmo IP, e um bloqueio automático atingiria todos |
| Agente do Windows fora do túnel | Agente pelo túnel | O SIEM continua recebendo eventos se a VPN cair |
| UDP como transporte | TCP | TCP dentro de TCP retransmite em dobro quando há perda |
| MTU 1420 no túnel | 1500 | Deixa espaço para os cabeçalhos externos e, na etapa 2, para a tag de autenticação |

## Risco conhecido: desvio pelo NAT do VirtualBox

Pela placa NAT, uma VM pode alcançar as redes do computador hospedeiro, incluindo a `10.10.10.0/24`. O tráfego chegaria como `10.10.10.1`, que está na `white_list` do Wazuh. A partir da etapa 4, a placa NAT do Kali e a do Windows ficam desconectadas durante os testes, e a separação só é aceita se a conexão direta falhar.
