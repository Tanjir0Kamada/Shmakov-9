import socket
import threading

host = input("Введите адрес сервера (Enter = localhost): ").strip() or "localhost"
port_str = input("Введите порт (Enter = 12345): ").strip() or "12345"
client_name = input("Введите имя: ").strip() or "user"

try:
    port = int(port_str)
except ValueError:
    print("Порт должен быть числом. Выход.")
    exit(1)

client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client_socket.settimeout(5)

try:
    client_socket.connect((host, port))
    client_socket.settimeout(None)
    print(f"Подключено к {host}:{port} как «{client_name}»")
except ConnectionRefusedError:
    print("Сервер недоступен. Проверьте, что сервер запущен.")
    client_socket.close()
    exit(1)
except socket.timeout:
    print("Таймаут подключения.")
    client_socket.close()
    exit(1)
except Exception as e:
    print(f"Ошибка подключения: {e}")
    client_socket.close()
    exit(1)

try:
    client_socket.send(client_name.encode('utf-8'))
except Exception as e:
    print(f"Не удалось отправить имя: {e}")
    client_socket.close()
    exit(1)


def receive_loop():
    while True:
        try:
            message = client_socket.recv(1024)
            if not message:
                print("\n[Сервер закрыл соединение]")
                break
            print(f"\n\n{message.decode('utf-8', errors='replace')}")
        except OSError:
            break
        except Exception as e:
            print(f"\n[Ошибка приёма: {e}]")
            break


threading.Thread(target=receive_loop, daemon=True).start()


try:
    while True:
        try:
            message = input("Введите сообщение: ")
        except (EOFError, KeyboardInterrupt):
            break

        if not message.strip():
            continue

        if message.strip().lower() == "/exit":
            try:
                client_socket.send("/exit".encode('utf-8'))
            except Exception:
                pass
            break

        try:
            client_socket.send(message.encode('utf-8'))
        except Exception as e:
            print(f"Ошибка отправки: {e}")
            break
except Exception as e:
    print(f"Ошибка в работе клиента: {e}")
finally:
    print("Отключение...")
    try:
        client_socket.close()
    except Exception:
        pass