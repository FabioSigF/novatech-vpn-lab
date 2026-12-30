# Modelo de ameaças

## O que proteger

- O conteúdo do tráfego entre o cliente e a rede interna.
- O acesso ao srv-app01, que só deve existir pela VPN.
- As chaves dos clientes, a partir da etapa 2.
- A visibilidade do SOC, mesmo com a VPN fora do ar.

## Quem ataca

| Atacante | Posição | Pode |
|---|---|---|
| Externo | Rede externa | Enviar qualquer pacote para a porta 51820 |
| No caminho | Entre o cliente e a vpn-gw | Ler, alterar, repetir e descartar pacotes |
| Com chave roubada | Qualquer lugar | Agir como um cliente legítimo |
| Interno | Estação da empresa | Criar uma VPN não autorizada para fora |

## Ameaças e correções

| Ameaça | Etapa 1 | Correção | Etapa |
|---|---|---|---|
| Ler o tráfego | **Vulnerável** | ChaCha20-Poly1305 | 2 |
| Alterar pacotes | **Vulnerável** | Tag de autenticação | 2 |
| Repetir pacotes | **Vulnerável** | Contador e janela deslizante | 2 |
| Fingir ser um cliente | **Vulnerável** | Handshake com chaves X25519 | 3 |
| Desviar o túnel trocando o endpoint | **Vulnerável** | Aceitar a troca só com mensagem autenticada | 2 |
| Usar o IP interno de outro cliente | Limitada: o ID ainda pode ser forjado | Vincular o IP à chave | 3 |
| Encher o log com pacotes inválidos | Tratada: um evento por motivo a cada 10 s | — | 1 |
| Esgotar a CPU com handshakes | Não se aplica | Rate limit e cookies | 5 |
| Chave roubada | Não se aplica | Revogação, ACL e detecção de IP novo | 5 |

## Fora do escopo

- Esconder que existe uma VPN: endereços, tamanhos e horários continuam visíveis.
- Computador do cliente já comprometido.
- Uso em produção.
