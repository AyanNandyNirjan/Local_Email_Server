import socket
import threading
import datetime
import os
import glob
import re

# Configuration
LISTEN_PORT = 2525
MAILBOX_DIR = 'mailbox'
HOSTS_FILE = 'hosts.txt'
STOP_SERVER = threading.Event()
SERVER_RUNNING = False

os.makedirs(MAILBOX_DIR, exist_ok=True)


def load_aliases():
    # returns dict email_lower -> ip
    aliases = {}
    if not os.path.isfile(HOSTS_FILE):
        return aliases
    with open(HOSTS_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split(':', 1)
            if len(parts) != 2:
                continue
            email = parts[0].strip()
            ip = parts[1].strip()
            if email and ip:
                aliases[email.lower()] = ip
    return aliases


def find_email_by_ip(ip_to_find):
    aliases = load_aliases()
    for email, ip in aliases.items():
        if ip == ip_to_find:
            return email  # already lowercased in key
    return None


def resolve_target(raw):
    raw = raw.strip()
    if not raw:
        return None
    # If it's direct IP, accept it
    ip_pattern = re.compile(r'^\d{1,3}(\.\d{1,3}){3}$')
    if ip_pattern.match(raw):
        return raw
    # Otherwise treat as email/alias and look up
    aliases = load_aliases()
    return aliases.get(raw.lower())


def get_own_outbound_ip():
    # Trick: connect to public DNS without sending data to get local IP
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        # fallback to localhost
        return "127.0.0.1"


def save_email(sender, subject, body):
    now = datetime.datetime.now()
    date_str = now.strftime("%d-%m-%y")       # e.g., 08-07-25
    time_str = now.strftime("%H-%M-%S")       # e.g., 14-24-05
    safe_sender = sender.replace('/', '_').replace('\\', '_').replace(' ', '_')
    filename = f"{safe_sender}____{date_str}____{time_str}.txt"
    path = os.path.join(MAILBOX_DIR, filename)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f"From: {sender}\nSubject: {subject}\nTime: {date_str} {time_str}\n\n{body}")
    print(f"\nEmail saved to {path}")


def handler(conn, addr):
    try:
        data = conn.recv(8192).decode('utf-8', errors='replace')
        lines = data.strip().split('\n', 2)
        if len(lines) == 3:
            sender, subject, body = lines
            save_email(sender, subject, body)
            conn.sendall("Email received and saved.\n".encode('utf-8'))
        else:
            conn.sendall(
                "Invalid email format.\n".encode('utf-8')
            )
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
        print(f"Email receiver server is running on port {LISTEN_PORT}")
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
        print("Server stopping...")


def send_mail():
    # Determine sender email from local IP
    own_ip = get_own_outbound_ip()
    sender_email = find_email_by_ip(own_ip)
    if not sender_email:
        sender_email = input(f"Your email not found for IP {own_ip}. Enter your email: ").strip()
    else:
        print(f"Sender email: {sender_email}")

    # Get receiver identifier
    while True:
        receiver_raw = input("Receiver email: ").strip()
        target_ip = resolve_target(receiver_raw)
        ip_pattern = re.compile(r'^\d{1,3}(\.\d{1,3}){3}$')
        if target_ip:
            break
        elif ip_pattern.match(receiver_raw):
            target_ip = receiver_raw
            break
        else:
            print("Unknown receiver.")

    subject = input("Subject: ").strip()
    print("Message:")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line == "":
            break
        lines.append(line)
    body = "\n".join(lines)

    message = f"{sender_email}\n{subject}\n{body}"

    print(f"Sending from {sender_email} to {receiver_raw}...")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5)
            s.connect((target_ip, LISTEN_PORT))
            s.sendall(message.encode('utf-8'))
            response = s.recv(2048).decode('utf-8', errors='replace')
            print(f"\nServer response: {response.strip()}")
    except ConnectionRefusedError:
        print("Connection refused. Is the receiver running and listening on port 2525?")
    except TimeoutError:
        print("Connection timed out. Is the target reachable?")
    except Exception as e:
        print(f"Failed to send mail: {e}")


def check_inbox():
    files = sorted(glob.glob(os.path.join(MAILBOX_DIR, '*.txt')))
    if not files:
        print("Inbox is empty.")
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
            print("Invalid selection.")
            return
        with open(files[i], 'r', encoding='utf-8') as f:
            content = f.read()
        print(f"\n--- {os.path.basename(files[i])} ---")
        print(content)
        print("--- end ---\n")
    except ValueError:
        print("Invalid input.")
    except Exception as e:
        print(f"Error reading email: {e}")


def main_menu():
    menu = """
===== Local Email Tool =====
1. Send Email
2. Check Inbox
3. Exit
"""
    while True:
        print(menu)
        choice = input("Select option [1-3]: ").strip()
        if choice == '1':
            send_mail()
        elif choice == '2':
            check_inbox()
        elif choice == '3':
            print("Exiting...")
            STOP_SERVER.set()
            break
        else:
            print("Invalid choice. Pick 1, 2, or 3.")


if __name__ == "__main__":
    server_thread = threading.Thread(target=server_loop, daemon=True)
    server_thread.start()

    try:
        main_menu()
    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        STOP_SERVER.set()
    finally:
        server_thread.join(timeout=2)
        print("Thank yor for using Localmail.")
