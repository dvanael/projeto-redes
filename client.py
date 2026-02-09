import socket, threading, random, time, uuid, psutil, json
from utils import choose_interface

MULTICAST_GROUP = "239.255.0.1"
MULTICAST_PORT = 50000
MULTICAST_TTL = 1
DELAY = 5


class Client:
    def __init__(self):
        self.bind_ip = choose_interface()
        self.tcp_port = random.randint(20000, 40000)
        self.mac = self.get_mac()
        self.metrics: dict = self.get_metrics()
        self.running = True

    def get_mac(self):
        mac = uuid.getnode()
        return ":".join(f"{(mac >> 8*i) & 0xff:02x}" for i in reversed(range(6)))

    def get_metrics(self):
        cpu_cores = psutil.cpu_count(logical=False)
        cpu_logical = psutil.cpu_count(logical=True)
        ram_free = psutil.virtual_memory().available // (1024 * 1024)
        disk_free = psutil.disk_usage("/").free // (1024 * 1024)

        interfaces = []
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()

        for iface, iface_addrs in addrs.items():
            for addr in iface_addrs:
                if addr.family == socket.AF_INET:
                    iface_type = "loopback" if iface == "lo" else "ethernet/wifi"
                    inter = {}
                    inter["name"] = iface
                    inter["ip"] = addr.address
                    inter["status"] = "UP" if stats[iface].isup else "DOWN"
                    inter["type"] = iface_type
                    interfaces.append(inter)

        if psutil.WINDOWS:
            os = "Windows"
        elif psutil.LINUX:
            os = "Linux"
        elif psutil.MACOS:
            os = "Mac OS"
        else:
            os = "Outros"

        return {
            "cpu_cores": cpu_cores,
            "cpu_logical": cpu_logical,
            "ram_free_mb": ram_free,
            "disk_free_mb": disk_free,
            "os": os,
            "interfaces": interfaces,
        }

    def multicast_hello(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, MULTICAST_TTL)
        sock.setsockopt(
            socket.IPPROTO_IP, socket.IP_MULTICAST_IF, socket.inet_aton(self.bind_ip)
        )

        while self.running:
            msg = f"HELLO;PORT={self.tcp_port}"
            sock.sendto(msg.encode(), (MULTICAST_GROUP, MULTICAST_PORT))
            print(f"[MULTICAST] {msg}")
            time.sleep(DELAY)

    def tcp_server(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind((self.bind_ip, self.tcp_port))
        sock.listen(5)

        print(f"[Cliente TCP] {self.bind_ip}:{self.tcp_port}")

        while self.running:
            conn, addr = sock.accept()
            cmd = conn.recv(1024).decode()

            if cmd == "GET_MAC":
                conn.send(f"MAC;{self.mac}".encode())

            elif cmd == "GET_METRICS":
                metrics = self.metrics
                conn.send(json.dumps(metrics).encode())

            conn.close()

    def start(self):
        threading.Thread(target=self.multicast_hello, daemon=True).start()
        threading.Thread(target=self.tcp_server, daemon=True).start()

        while True:
            time.sleep(1)


if __name__ == "__main__":
    Client().start()
