import socket
import datetime
import os

HOST = '0.0.0.0'  
PORT = 2525       
MAILBOX_DIR = 'mailbox'

os.makedirs(MAILBOX_DIR, exist_ok=True)

def save_email(sender, subject, body):
    now = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = os.path.join(MAILBOX_DIR, f"email_{now}.txt")
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"From: {sender}\nSubject: {subject}\nTime: {now}\n\n{body}")
    print(f"\n📩 Email saved to {filename}")

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.bind((HOST, PORT))
    s.listen()
    print(f"📬 Email Server is listening on port {PORT}...")

    while True:
        conn, addr = s.accept()
        with conn:
            print(f"\n📥 Connection from {addr}")
            data = conn.recv(4096).decode('utf-8')
            lines = data.strip().split('\n', 2)
            if len(lines) == 3:
                sender, subject, body = lines
                save_email(sender, subject, body)
                conn.sendall("✅ Email received and saved.\n".encode('utf-8'))

            else:
                conn.sendall("❌ Invalid email format.\n")
