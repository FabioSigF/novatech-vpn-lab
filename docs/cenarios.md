# Cenários de ataque e defesa

Cada cenário segue o ciclo ataque → evidência → detecção → correção → reteste.

| # | Cenário | MITRE ATT&CK | Onde detectar | Correção | Situação |
|---|---|---|---|---|---|
| 1 | Captura de tráfego no túnel sem criptografia | T1040 | Não detectável pela rede: a escuta é passiva | Criptografia (etapa 2) | Ataque pronto |
| 2a | Desvio do túnel com endpoint forjado | T1557 | Evento `endpoint_mudou` | Autenticar a mensagem (etapa 2) | Ataque pronto |
| 2b | Adulteração de pacotes | T1565.002 | Descarte por tag inválida | AEAD (etapa 2) | Planejado |
| 2c | Replay de pacotes | Sem técnica específica | Descarte por contador repetido | Janela anti-replay (etapa 2) | Planejado |
| 3 | Chave de cliente roubada | T1552.004, T1078, T1133 | IP novo, sessões simultâneas, horário | Revogação e ACL | Planejado |
| 4 | Scan e movimento lateral pelo túnel | T1046, T1021.004 | Suricata na interface da VPN | ACL por cliente | Planejado |
| 5 | Flood de handshakes | T1499 | Taxa de handshakes | Rate limit e cookies | Planejado |
| 6 | VPN não autorizada no Windows | T1572 | Sysmon | Controle de aplicações | Planejado |

## Modelo de registro

Para cada cenário: objetivo, comandos, evidência no Wireshark, evento ou regra, técnica MITRE, correção, resultado do reteste e limitações.
