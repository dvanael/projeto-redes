import psutil, socket


def choose_interface():
    """Função para escolher uma interface de rede."""
    interfaces = {}
    for iface, addrs in psutil.net_if_addrs().items():
        for addr in addrs:
            if addr.family == socket.AF_INET:
                interfaces[iface] = addr.address

    print("\nInterfaces disponíveis:")
    names = list(interfaces.keys())
    for i, name in enumerate(names):
        print(f"{i} - {name} ({interfaces[name]})")

    return interfaces[names[int(input("Escolha a interface: "))]]
