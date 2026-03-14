import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from Backend.config import TEMP_DIR, ALLOWED_EXTENSIONS
from Backend.main import _result


class UploadHandler(BaseHTTPRequestHandler):

    server_version = "PrintlaneUploadServer/1.0"

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()

        html = """
        <html>
        <head><title>Printlane Upload</title></head>
        <body>
        <h2>Upload File to Printlane</h2>
        <form enctype="multipart/form-data" method="post">
        <input name="file" type="file" required/>
        <input type="submit" value="Upload"/>
        </form>
        </body>
        </html>
        """

        self.wfile.write(html.encode())

    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)

        boundary = self.headers['Content-Type'].split("=")[1].encode()
        parts = post_data.split(boundary)

        for part in parts:
            if b"filename=" in part:
                header, file_data = part.split(b"\r\n\r\n", 1)
                file_data = file_data.rstrip(b"\r\n--")

                filename = header.split(b'filename="')[1].split(b'"')[0].decode()

                _, ext = os.path.splitext(filename)
                ext = ext.lower()

                if ext not in ALLOWED_EXTENSIONS:
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b"Unsupported file type.")
                    return

                save_path = os.path.join(TEMP_DIR, filename)

                with open(save_path, "wb") as f:
                    f.write(file_data)

                self.server.uploaded_file = save_path

                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Upload successful. You may return to kiosk.")

                return

        self.send_response(400)
        self.end_headers()
        self.wfile.write(b"Upload failed.")


class WifiUploadServer:

    def __init__(self, host="0.0.0.0", port=8000):
        self.host = host
        self.port = port
        self.httpd = HTTPServer((self.host, self.port), UploadHandler)
        self.httpd.uploaded_file = None
        self.thread = None

    def start(self):
        self.thread = threading.Thread(target=self.httpd.serve_forever)
        self.thread.daemon = True
        self.thread.start()

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def get_uploaded_file(self):
        return self.httpd.uploaded_file