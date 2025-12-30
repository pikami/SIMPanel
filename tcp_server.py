"""
TCP Server Module
Handles TCP server operations for client connections using uasyncio.
"""

import uasyncio as asyncio


class TCPServer:
    """
    Handles TCP server for client connections using async streams.
    Implements UARTReceiver interface to receive and broadcast UART messages to TCP clients.
    """
    """Handles TCP server for client connections using async streams"""

    def __init__(self, port=1234, on_client_connected=None, on_data_received=None):
        """
        Initialize TCP server

        Args:
            port: Port number to listen on (default: 1234)
            on_client_connected: Async callback function(reader, writer, addr) called when a client connects
            on_data_received: Async callback function(reader, writer, data) called when data is received from a client
        """
        self.port = port
        self.on_client_connected = on_client_connected
        self.on_data_received = on_data_received
        self.clients = []  # List of (reader, writer, addr) tuples
        self._server = None

    async def _handle_client(self, reader, writer):
        """Handle a single client connection"""
        addr = writer.get_extra_info('peername')
        self.clients.append((reader, writer, addr))

        if self.on_client_connected:
            await self.on_client_connected(reader, writer, addr)

        try:
            while True:
                data = await reader.read(1024)
                if not data:  # Client disconnected
                    break
                if self.on_data_received:
                    await self.on_data_received(reader, writer, data)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"Error handling client {addr}: {e}")
        finally:
            self._remove_client(reader, writer)

    async def start(self):
        """Start the TCP server"""
        self._server = await asyncio.start_server(self._handle_client, '0.0.0.0', self.port)
        print(f"TCP server started on port {self.port}")
        return self._server

    async def process(self, data):
        """
        Process incoming UART data by broadcasting it to all TCP clients.
        This method implements the UARTReceiver interface.

        Args:
            data: bytes received from UART
        """
        await self.broadcast(data)

    async def broadcast(self, data):
        """
        Send data to all connected clients

        Args:
            data: bytes to send to all clients
        """
        disconnected = []
        for reader, writer, addr in self.clients[:]:
            try:
                writer.write(data)
                await writer.drain()
            except Exception as e:
                print(f"Error broadcasting to {addr}: {e}")
                disconnected.append((reader, writer))

        # Remove disconnected clients
        for reader, writer in disconnected:
            self._remove_client(reader, writer)

    async def send_to_client(self, writer, data):
        """
        Send data to a specific client

        Args:
            writer: The StreamWriter to send to
            data: bytes to send
        """
        try:
            writer.write(data)
            await writer.drain()
        except Exception as e:
            print(f"Error sending to client: {e}")
            # Find and remove the client
            for reader, w, addr in self.clients[:]:
                if w == writer:
                    self._remove_client(reader, writer)
                    break

    def _remove_client(self, reader, writer):
        """
        Remove a client from the clients list

        Args:
            reader: The StreamReader
            writer: The StreamWriter
        """
        try:
            writer.close()
            # Wait for the writer to close (but don't block)
            asyncio.create_task(writer.wait_closed())
        except:
            pass

        # Remove from clients list
        self.clients = [(r, w, a) for r, w, a in self.clients if r != reader or w != writer]

    def get_client_count(self):
        """Get the number of connected clients"""
        return len(self.clients)

    async def close(self):
        """Close the server and all client connections"""
        # Close all clients
        for reader, writer, addr in self.clients[:]:
            self._remove_client(reader, writer)

        # Close server
        if self._server:
            self._server.close()
            await self._server.wait_closed()

