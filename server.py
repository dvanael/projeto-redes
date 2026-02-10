import socket, json, threading, time, psutil, struct, requests
from utils import choose_interface

MULTICAST_GROUP = "239.255.0.1"
MULTICAST_PORT = 50000
API_URL = "http://localhost:8888"


def avarange(l: list):
    if l:
        return round(sum(l) / len(l), 2)
    return 0


class ClientInfo:
    def __init__(self, ip, port):
        self.ip = ip
        self.port = port
        self.last_seen = time.time()
        self.mac = None
        self.metrics = None

    def update(self):
        self.last_seen = time.time()

    def is_online(self):
        return (time.time() - self.last_seen) <= 30

    def age(self):
        return round(time.time() - self.last_seen, 1)

    def __str__(self):
        status = "ON" if self.is_online() else "OFF"
        return f"{self.ip}:{self.port} | MAC={self.mac} | {status} | {self.age()}s"


class DiscoveryServer:
    def __init__(self):
        self.bind_ip = choose_interface()
        self.clients = {}

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("", MULTICAST_PORT))

        mreq = struct.pack(
            "4s4s", socket.inet_aton(MULTICAST_GROUP), socket.inet_aton(self.bind_ip)
        )
        self.sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)

    def listen(self):
        print(f"[Servidor] Multicast {MULTICAST_GROUP}:{MULTICAST_PORT}")

        while True:
            data, addr = self.sock.recvfrom(1024)
            msg = data.decode()
            ip = addr[0]

            if msg.startswith("HELLO"):
                port = int(msg.split("=")[1])
                key = (ip, port)

                if key not in self.clients:
                    self.clients[key] = ClientInfo(ip, port)
                    print(f"[Novo cliente] {ip}:{port}")

                self.clients[key].update()

    def build_data(self):
        now = time.time()
        online = []
        offline = []
        cpu_vals = []
        ram_vals = []
        disk_vals = []

        for c in self.clients.values():
            status = "ONLINE" if c.is_online() else "OFFLINE"

            if c.metrics:
                if status == "ONLINE":
                    cpu_vals.append(c.metrics["cpu_cores"])
                    ram_vals.append(c.metrics["ram_free_mb"])
                    disk_vals.append(c.metrics["disk_free_mb"])

            entry = {
                "ip": c.ip,
                "status": status,
                "last_seen_seconds": c.age(),
                "metrics": c.metrics,
            }

            if status == "ONLINE":
                online.append(entry)
            else:
                offline.append(entry)

        data = {
            "generated_at": now,
            "summary": {
                "total_clients": len(self.clients),
                "online_clients": len(online),
                "offline_clients": len(offline),
                "avg_cpu_cores": avarange(cpu_vals),
                "avg_ram_free_mb": avarange(ram_vals),
                "avg_disk_free_mb": avarange(disk_vals),
            },
            "clients": online + offline,
        }

        return data

    def export_json(self):
        with open("json/file.json", "w") as f:
            json.dump(self.build_data(), f, indent=4)

    def sending(self, url):
        data = self.build_data()
        requests.post(url, json=data, timeout=5)

    def seding_loop(self):
        while True:
            try:
                self.sending(f"{API_URL}/api/update")
            except Exception:
                continue
            finally:
                time.sleep(5)

    def ask_mac(self, key):
        ip, port = key
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((ip, port))
            sock.send(b"GET_MAC")
            resp = sock.recv(1024).decode()
            sock.close()

            if resp.startswith("MAC;"):
                self.clients[key].mac = resp.split(";")[1]

        except Exception as e:
            print(f"Erro TCP {ip}:{port} -> {e}")

    def ask_metrics(self, key):
        ip, port = key
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((ip, port))
            sock.send(b"GET_METRICS")

            data = sock.recv(8192).decode()
            sock.close()

            self.clients[key].metrics = json.loads(data)

        except Exception as e:
            print(f"Erro ao obter métricas de {ip}:{port} -> {e}")

    def show_client_details(self, key):
        c = self.clients[key]

        if not c.metrics:
            print("Métricas ainda não coletadas.")
            return

        m = c.metrics
        print("\nDETALHES DO CLIENTE")
        print(f"IP: {c.ip}")
        print(f"Núcleos Físicos: {m['cpu_cores']}")
        print(f"Núcleos Lógicos: {m['cpu_logical']}")
        print(f"RAM livre: {m['ram_free_mb']}MB")
        print(f"Disco livre: {m['disk_free_mb']}MB")
        print(f"Sistema Operacional: {m['os']}")
        print("Interfaces:")
        for i in m["interfaces"]:
            print(f" - {i['name']} | {i['ip']} | {i['status']} | {i['type']}")

    def menu(self):
        while True:
            print("\n1 - Listar clientes")
            print("2 - Buscar MACs e Infos")
            print("3 - Detalhar cliente")
            print("4 - Gerar JSON")
            print("0 - Sair")
            op = input("> ")

            if op == "1":
                for c in self.clients.values():
                    print(c)

            elif op == "2":
                for key in self.clients:
                    self.ask_mac(key)
                    self.ask_metrics(key)

            elif op == "3":
                value = input("IP:PORT : ")
                ip, port = value.split(":")
                self.show_client_details((ip, int(port)))

            elif op == "4":
                self.export_json()

            elif op == "0":
                exit()

    def start(self):
        threading.Thread(target=self.listen, daemon=True).start()
        threading.Thread(target=self.seding_loop, daemon=True).start()

        self.menu()


if __name__ == "__main__":
    DiscoveryServer().start()
