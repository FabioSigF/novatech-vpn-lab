"""Leitura e validação do arquivo TOML."""

import tomllib
from dataclasses import dataclass, field
from ipaddress import IPv4Interface, IPv4Network


class ConfigInvalida(ValueError):
    pass


@dataclass
class Par:
    """O outro lado do túnel."""
    nome: str
    id: int
    redes: list[IPv4Network]                  # o que pode vir dele e o que vai para ele
    endpoint: tuple[str, int] | None = None   # IP e porta reais


@dataclass
class Config:
    nome: str
    id: int
    interface: str
    endereco: IPv4Interface
    escuta: tuple[str, int]
    mtu: int = 1420
    keepalive: int = 0                        # segundos; 0 desliga
    pares: list[Par] = field(default_factory=list)

    def rotas(self) -> list[IPv4Network]:
        """Redes dos pares que o endereço da própria TUN ainda não cobre."""
        return [r for p in self.pares for r in p.redes if not r.subnet_of(self.endereco.network)]


def _endpoint(texto: str) -> tuple[str, int]:
    ip, _, porta = texto.rpartition(":")
    if not ip or not porta.isdigit() or not 0 <= int(porta) <= 65535:
        raise ConfigInvalida(f"endereço inválido: {texto!r} (use IP:porta)")
    return ip, int(porta)


def interpretar(dados: dict) -> Config:
    try:
        local = dados["local"]
        pares = [
            Par(
                nome=p["nome"],
                id=int(p["id"]),
                redes=[IPv4Network(r) for r in p["redes"]],
                endpoint=_endpoint(p["endpoint"]) if "endpoint" in p else None,
            )
            for p in dados.get("par", [])
        ]
        config = Config(
            nome=local["nome"],
            id=int(local["id"]),
            interface=local.get("interface", "minivpn0"),
            endereco=IPv4Interface(local["endereco"]),
            escuta=_endpoint(local["escuta"]),
            mtu=int(local.get("mtu", 1420)),
            keepalive=int(local.get("keepalive", 0)),
            pares=pares,
        )
    except KeyError as erro:
        raise ConfigInvalida(f"campo obrigatório ausente: {erro.args[0]}") from erro

    if not config.pares:
        raise ConfigInvalida("configure pelo menos um [[par]]")
    ids = [config.id] + [p.id for p in config.pares]
    if len(set(ids)) != len(ids):
        raise ConfigInvalida("há ids repetidos")
    if any(not 0 <= i <= 0xFFFFFFFF for i in ids):
        raise ConfigInvalida("o id precisa caber em 4 bytes")
    redes = [r for p in config.pares for r in p.redes]
    if len(set(redes)) != len(redes):
        raise ConfigInvalida("a mesma rede está em dois pares")
    return config


def carregar(caminho: str) -> Config:
    with open(caminho, "rb") as arquivo:
        return interpretar(tomllib.load(arquivo))
