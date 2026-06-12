import socket

SERVER_IP = '192.168.0.101'  
PORT = 2525

sender = input("From: ")
subject = input("Subject: ")
body = input("Message: ")

message = f"{sender}\n{subject}\n{body}"

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect((SERVER_IP, PORT))
    s.sendall(message.encode('utf-8'))
    response = s.recv(1024).decode('utf-8')
    print("\n📨 Server response:", response)
