"""
Web Server Module
Simple HTTP server for serving module status and other endpoints using uasyncio.
"""

import uasyncio as asyncio
import os

class WebServer:
    """Simple HTTP server for serving endpoints"""

    def __init__(self, port=80, module_status=None, logger=None):
        """
        Initialize web server

        Args:
            port: Port number to listen on (default: 80)
            module_status: ModuleStatus instance to query for status
            logger: Optional logger instance for logging
        """
        self.port = port
        self.module_status = module_status
        self.logger = logger
        self._server = None

    async def _handle_client(self, reader, writer):
        """Handle a single HTTP client connection"""
        try:
            # Read request line
            request_line = await reader.readline()
            if not request_line:
                return

            request_line = request_line.decode('utf-8', 'ignore').strip()
            if self.logger:
                self.logger.printLn("HTTP request:", request_line)

            # Parse request
            parts = request_line.split()
            if len(parts) < 2:
                await self._send_error(writer, 400, "Bad Request")
                return

            method = parts[0]
            path = parts[1]

            # Read remaining headers (we'll just consume them)
            while True:
                line = await reader.readline()
                if not line or line == b'\r\n':
                    break

            # Handle GET requests
            if method == 'GET':
                await self._handle_get(writer, path)
            else:
                await self._send_error(writer, 405, "Method Not Allowed")

        except Exception as e:
            if self.logger:
                self.logger.printLn("HTTP error:", e)
            try:
                await self._send_error(writer, 500, "Internal Server Error")
            except:
                pass
        finally:
            try:
                writer.close()
                await writer.wait_closed()
            except:
                pass

    async def _handle_get(self, writer, path):
        """Handle GET requests"""
        if path == '/status':
            await self._handle_status(writer)
        elif path == '/' or path == '/index.html':
            await self._handle_root(writer)
        elif path == '/sd':
            await self._handle_log_list(writer)
        elif path.startswith('/sd/'):
            # Extract filename from path
            filename = path[4:]  # Remove '/sd/' prefix
            await self._handle_log_file(writer, filename)
        else:
            await self._send_error(writer, 404, "Not Found")

    async def _handle_status(self, writer):
        """Handle /status endpoint - return JSON with module status"""
        if not self.module_status:
            await self._send_json(writer, {'error': 'ModuleStatus not available'}, 503)
            return

        status = self.module_status.get_status()
        await self._send_json(writer, status, 200)

    async def _handle_root(self, writer):
        """Handle root endpoint - simple HTML page"""
        html = b"""<!DOCTYPE html>
<html>
<head>
    <title>SIMPanel Status</title>
    <meta charset="UTF-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        h1 { color: #333; }
        .status { background: #f5f5f5; padding: 20px; border-radius: 5px; }
        a { color: #0066cc; text-decoration: none; }
        a:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <h1>SIMPanel Status</h1>
    <div class="status">
        <p><a href="/status">View JSON Status</a></p>
    </div>
</body>
</html>"""
        await self._send_response(writer, html, 200, 'text/html')

    async def _handle_log_list(self, writer):
        """Handle /sd endpoint - return JSON list of log files"""
        log_dir = '/sd'
        try:
            # List files in log directory
            files = os.listdir(log_dir)
            # Filter to only include files (not directories) and sort them
            file_list = []
            for item in files:
                item_path = log_dir + '/' + item
                try:
                    # Check if it's a file by trying to stat it
                    # In MicroPython, directories will typically fail or have different stat results
                    stat = os.stat(item_path)
                    # Try to open as file to confirm it's a file
                    try:
                        with open(item_path, 'r'):
                            file_list.append(item)
                    except:
                        # If we can't open it as a file, skip it
                        pass
                except OSError:
                    # If stat fails, skip this item
                    pass

            file_list.sort()
            await self._send_json(writer, {'files': file_list}, 200)
        except OSError as e:
            # Directory might not exist
            await self._send_json(writer, {'error': f'Failed to list log directory: {e}', 'files': []}, 404)
        except Exception as e:
            if self.logger:
                self.logger.printLn("Error listing logs:", e)
            await self._send_json(writer, {'error': 'Internal server error', 'files': []}, 500)

    async def _handle_log_file(self, writer, filename):
        """Handle /sd/<filename> endpoint - return contents of log file"""
        # Security: prevent directory traversal
        if '..' in filename or '/' in filename or '\\' in filename:
            await self._send_error(writer, 400, "Bad Request: Invalid filename")
            return

        file_path = '/sd/' + filename
        try:
            # Check if file exists
            try:
                os.stat(file_path)
            except OSError:
                await self._send_error(writer, 404, "File Not Found")
                return

            # Read file contents
            with open(file_path, 'r') as f:
                content = f.read()

            # Send as plain text
            content_bytes = content.encode('utf-8')
            await self._send_response(writer, content_bytes, 200, 'text/plain')
        except OSError as e:
            await self._send_error(writer, 500, f"Failed to read file: {e}")
        except Exception as e:
            if self.logger:
                self.logger.printLn("Error reading log file:", e)
            await self._send_error(writer, 500, "Internal Server Error")

    async def _send_json(self, writer, data, status_code=200):
        """Send JSON response"""
        # Simple JSON encoding (MicroPython compatible)
        json_str = self._json_encode(data)
        json_bytes = json_str.encode('utf-8')
        await self._send_response(writer, json_bytes, status_code, 'application/json')

    def _json_encode(self, obj):
        """Simple JSON encoder for MicroPython (handles basic types)"""
        if obj is None:
            return 'null'
        elif isinstance(obj, bool):
            return 'true' if obj else 'false'
        elif isinstance(obj, (int, float)):
            return str(obj)
        elif isinstance(obj, str):
            # Escape special characters
            escaped = obj.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')
            return f'"{escaped}"'
        elif isinstance(obj, dict):
            items = []
            for key, value in obj.items():
                items.append(f'{self._json_encode(str(key))}:{self._json_encode(value)}')
            return '{' + ','.join(items) + '}'
        elif isinstance(obj, (list, tuple)):
            items = [self._json_encode(item) for item in obj]
            return '[' + ','.join(items) + ']'
        else:
            return self._json_encode(str(obj))

    async def _send_response(self, writer, body, status_code=200, content_type='text/plain'):
        """Send HTTP response"""
        status_text = {
            200: 'OK',
            400: 'Bad Request',
            404: 'Not Found',
            405: 'Method Not Allowed',
            500: 'Internal Server Error',
            503: 'Service Unavailable'
        }.get(status_code, 'Unknown')

        headers = f"""HTTP/1.1 {status_code} {status_text}
Content-Type: {content_type}; charset=utf-8
Content-Length: {len(body)}
Connection: close

"""
        response = headers.encode('utf-8') + body
        writer.write(response)
        await writer.drain()

    async def _send_error(self, writer, status_code, message):
        """Send error response"""
        error_body = f"""<!DOCTYPE html>
<html>
<head><title>{status_code} {message}</title></head>
<body>
    <h1>{status_code} {message}</h1>
</body>
</html>"""
        await self._send_response(writer, error_body.encode('utf-8'), status_code, 'text/html')

    async def start(self):
        """Start the web server"""
        self._server = await asyncio.start_server(self._handle_client, '0.0.0.0', self.port)
        if self.logger:
            self.logger.printLn(f"Web server started on port {self.port}")
        else:
            print(f"Web server started on port {self.port}")
        return self._server

    async def close(self):
        """Close the web server"""
        if self._server:
            self._server.close()
            await self._server.wait_closed()

