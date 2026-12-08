"""Direcciones de la red local que `iniciar.ps1 -EnRed` agrega a ALLOWED_HOSTS."""
import ipaddress


def hosts_de_red(valor):
    """Devuelve las IPv4 privadas de `valor` (separadas por comas) y descarta el resto.

    Solo se aceptan direcciones privadas: un nombre o un comodín como `*` dejaría que
    el servidor respondiera a cualquier encabezado Host.
    """
    hosts = []
    for parte in (valor or '').split(','):
        try:
            ip = ipaddress.ip_address(parte.strip())
        except ValueError:
            continue
        privada = ip.version == 4 and ip.is_private and not (ip.is_loopback or ip.is_link_local)
        if privada and str(ip) not in hosts:
            hosts.append(str(ip))
    return hosts
