# Protocolo da mini-VPN

Versão 1, etapa 1. Transporte: UDP, porta 51820.

## Encapsulamento

```
| IP externo (20) | UDP (8) | mini-VPN (16) | pacote IP original |
```

O túnel acrescenta **44 bytes** a cada pacote. Um ping de 84 bytes sai com 128, e com 142 no Wireshark, que soma os 14 do Ethernet.

## Cabeçalho

| Posição | Tamanho | Campo | Valor |
|---|---|---|---|
| 0 | 1 | Versão | `1` |
| 1 | 1 | Tipo | `1` dados, `2` keepalive |
| 2 | 2 | Reservado | `0`; outro valor é descartado |
| 4 | 4 | ID do emissor | Definido na configuração |
| 8 | 8 | Contador | Cresce a cada mensagem enviada |

Todos os campos usam big-endian.

## Regras de recebimento

1. Cabeçalho inválido: descarta.
2. ID que não está na configuração: descarta.
3. Pacote interno com IP de origem que não pertence ao par: descarta.
4. Só depois disso atualiza o endpoint do par e entrega o pacote ao kernel.

## Comparação com o WireGuard

| | mini-VPN, etapa 1 | WireGuard |
|---|---|---|
| Cabeçalho de dados | 16 bytes | 16 bytes |
| Identificação | ID do emissor, fixo | Índice do receptor, sorteado a cada handshake |
| Contador | Enviado, não verificado | Nonce da cifra e base do anti-replay |
| Proteção | Nenhuma | ChaCha20-Poly1305, com tag de 16 bytes |
| Troca de endpoint | Qualquer mensagem bem formada | Só mensagem autenticada |
| Redes por par | `redes` | `AllowedIPs` |
