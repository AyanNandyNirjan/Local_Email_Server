import socket
import threading
import datetime
import os
import glob

# Configuration
LISTEN_PORT = 2525
MAILBOX_DIR = 'mailbox'
SERVER_RUNNING = False
SERVER_THREAD = None
STOP_SERVER = threading.Event()

os.makedirs(MAILBOX_DIR, exist_ok=True)


def save_email(sender, subject, body):
    now = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = os.path.join(MAILBOX_DIR, f"email_{now}.txt")
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"From: {sender}\nSubject: {subject}\nTime: {now}\n\n{body}")
    print(f"\n📩 Email saved to {filename}")


def handler(conn, addr):
    try:
        data = conn.recv(8192).decode('utf-8', errors='replace')
        lines = data.strip().split('\n', 2)
        if len(lines) == 3:
            sender, subject, body = lines
            save_email(sender, subject, body)
            conn.sendall("✅ Email received and saved.\n".encode('utf-8'))
        else:
            conn.sendall("❌ Invalid email format. Expecting sender, subject, body separated by newlines.\n".encode('utf-8'))
    except Exception as e:
        print(f"Error handling connection from {addr}: {e}")
    finally:
        conn.close()


def server_loop():
    global SERVER_RUNNING
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('0.0.0.0', LISTEN_PORT))
        except OSError as e:
            print(f"Failed to bind to port {LISTEN_PORT}: {e}")
            return
        s.listen()
        SERVER_RUNNING = True
        print(f"📬 Email server is listening on port {LISTEN_PORT}...")
        while not STOP_SERVER.is_set():
            try:
                s.settimeout(1.0)
                conn, addr = s.accept()
            except socket.timeout:
                continue
            except Exception as e:
                print(f"Listener error: {e}")
                continue
            threading.Thread(target=handler, args=(conn, addr), daemon=True).start()
        SERVER_RUNNING = False
        print("🛑 Email server stopped.")


def start_server():
    global SERVER_THREAD
    if SERVER_RUNNING:
        print("📌 Server is already running.")
        return
    STOP_SERVER.clear()
    SERVER_THREAD = threading.Thread(target=server_loop, daemon=True)
    SERVER_THREAD.start()


def stop_server():
    if not SERVER_RUNNING:
        return
    STOP_SERVER.set()
    if SERVER_THREAD:
        SERVER_THREAD.join(timeout=2)


def send_mail():
    target = input("Receiver IP (e.g., 192.168.0.105): ").strip()
    if not target:
        print("❌ Invalid IP.")
        return
    sender = input("From: ").strip()
    subject = input("Subject: ").strip()
    print("Enter message body. Finish with a blank line:")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    body = "\n".join(lines)
    message = f"{sender}\n{subject}\n{body}"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5)
            s.connect((target, LISTEN_PORT))
            s.sendall(message.encode('utf-8'))
            response = s.recv(2048).decode('utf-8', errors='replace')
            print(f"\n📨 Server response: {response.strip()}")
    except Exception as e:
        print(f"❌ Failed to send mail: {e}")


def check_inbox():
    files = sorted(glob.glob(os.path.join(MAILBOX_DIR, 'email_*.txt')))
    if not files:
        print("📭 Inbox is empty.")
        return
    print("\nAvailable emails:")
    for idx, path in enumerate(files, 1):
        print(f"{idx}. {os.path.basename(path)}")
    try:
        choice = input("Enter number to view (or press Enter to cancel): ").strip()
        if choice == "":
            return
        i = int(choice) - 1
        if not (0 <= i < len(files)):
            print("❌ Invalid selection.")
            return
        with open(files[i], 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"\n--- {os.path.basename(files[i])} ---")
        print(content)
        print("--- end ---\n")
    except ValueError:
        print("❌ Invalid input.")
    except Exception as e:
        print(f"Error reading email: {e}")


def main_menu():
    print("""
===== Local Email Tool =====
1. Start email receiver server
2. Send mail to another machine
3. Check inbox (received emails)
4. Stop receiver server
5. Exit
""")
    while True:
        choice = input("Select option [1-5]: ").strip()
        if choice == '1':
            start_server()
        elif choice == '2':
            send_mail()
        elif choice == '3':
            check_inbox()
        elif choice == '4':
            stop_server()
        elif choice == '5':
            stop_server()
            print("👋 Goodbye.")
            break
        else:
            print("❌ Invalid choice. Pick 1-5.")


if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        stop_server()
        print("\nInterrupted, exiting.")
