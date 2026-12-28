import socket
import threading
import itertools

HOST = 'localhost'
PORT = 12345
MAX_CLIENTS = 4

server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    server_socket.bind((HOST, PORT))
    server_socket.listen(MAX_CLIENTS)
except OSError as e:
    print(f"Ошибка запуска сервера: {e}")
    server_socket.close()
    exit(1)

print(f"Сервер запущен на {HOST}:{PORT}")

clients = {}
client_ids = itertools.count(1)
lock = threading.Lock()


def broadcast(sender_id, text):
    with lock:
        sender_name = clients.get(sender_id, {}).get("name", f"user{sender_id}")
        targets = [
            (cid, info)
            for cid, info in clients.items()
            if cid != sender_id and info["name"] is not None
        ]

    payload = f"{sender_name}: {text}".encode('utf-8')

    for cid, info in targets:
        try:
            info["sock"].send(payload)
        except Exception:
            pass


def handle_client(client_socket, addr, client_id):
    print(f"Подключился клиент #{client_id}: {addr}")

    name = None
    try:
        raw = client_socket.recv(1024)
        if not raw:
            raise ConnectionError("Клиент закрыл соединение до авторизации")

        name = raw.decode('utf-8', errors='replace').strip() or f"user{client_id}"

        with lock:
            clients[client_id]["name"] = name

        ip = addr[0]
        print(f"Авторизован: {name} (id={client_id}, ip={ip})")

        while True:
            data = client_socket.recv(1024)
            if not data:
                break

            text = data.decode('utf-8', errors='replace').strip()
            if not text:
                continue

            print(f"{name} ({ip}): {text}")

            if text.lower() == "/exit":
                print(f"{name} запросил отключение")
                break

            broadcast(client_id, text)

    except ConnectionResetError:
        print(f"Клиент #{client_id} ({addr}) разорвал соединение")
    except ConnectionError as e:
        print(f"Клиент #{client_id}: {e}")
    except Exception as e:
        print(f"Клиент #{client_id}: ошибка: {e}")
    finally:
        with lock:
            clients.pop(client_id, None)
        try:
            client_socket.close()
        except Exception:
            pass
        print(f"Клиент #{client_id} ({name or 'без имени'}) отключился")


try:
    while True:
        client_socket, addr = server_socket.accept()

        with lock:
            if len(clients) >= MAX_CLIENTS:
                try:
                    client_socket.send("Сервер занят: максимум 4 клиента".encode('utf-8'))
                    client_socket.close()
                except Exception:
                    pass
                print(f"Отклонён клиент {addr}: лимит {MAX_CLIENTS} достигнут")
                continue

            client_id = next(client_ids)
            clients[client_id] = {
                "sock": client_socket,
                "name": None,
                "addr": addr,
            }

        threading.Thread(
            target=handle_client,
            args=(client_socket, addr, client_id),
            daemon=True
        ).start()

except KeyboardInterrupt:
    print("\nСервер остановлен")
finally:
    server_socket.close()