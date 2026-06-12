import socket
import threading
import datetime
import os
import glob
import sys

LISTEN_PORT = 2525
MAILBOX_DIR = 'mailbox'
STOP_SERVER = threading.Event()
SERVER_RUNNING = False

os.makedirs(MAILBOX_DIR, exist_ok=True)


def save_email(sender, subject, body):
    now = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = os.path.join(MAILBOX_DIR, f"email_{now}.txt")
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"From: {sender}\nSubject: {subject}\nTime: {now}\n\n{body}")
    print(f"\nEmail saved to {filename}")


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
                "Invalid email format. Expecting sender, subject, body separated by newlines.\n".encode('utf-8')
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
        print(f"\nEmail receiver server is running on port {LISTEN_PORT}.")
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
    target = input("Receiver IP: ").strip()
    if not target:
        print("Invalid IP.")
        return
    sender = input("From: ").strip()
    subject = input("Subject: ").strip()
    print("Message:\n")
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
    message = f"{sender}\n{subject}\n{body}"
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(5)
            s.connect((target, LISTEN_PORT))
            s.sendall(message.encode('utf-8'))
            response = s.recv(2048).decode('utf-8', errors='replace')
            print(f"\nServer response: {response.strip()}")
    except Exception as e:
        print(f"Failed to send mail: {e}")


def check_inbox():
    files = sorted(glob.glob(os.path.join(MAILBOX_DIR, 'email_*.txt')))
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
===== AFR Email Server =====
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
        print("Server Stopped Successfully.")
