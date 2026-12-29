import argparse
import socket

from engine import make_server


def local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.168.255.255", 9))     # sends nothing
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def main():
    parser = argparse.ArgumentParser(description="Send files between devices")
    parser.add_argument("folder", nargs="?", default="QuickDrop-files")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--ip", help="this computer's Wi-Fi address")
    args = parser.parse_args()
    server = make_server(args.folder, "0.0.0.0", args.port)
    url = f"http://{args.ip or local_ip()}:{args.port}/{server.token}/"
    try:
        import qrcode
        code = qrcode.QRCode(border=2)
        code.add_data(url)
        code.print_ascii(invert=True)
    except ImportError:
        print("for a QR code: pip install qrcode")
    print(f"open on your phone: {url}\nfolder: {server.folder.resolve()}\n"
          "Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
