"""
TCP Server Module
Handles TCP server operations for client connections.
"""

import socket


class TCPServer:
    """Handles TCP server for client connections"""
    
    def __init__(self, port=1234, on_client_connected=None, on_data_received=None):
        """
        Initialize TCP server
        
        Args:
            port: Port number to listen on (default: 1234)
            on_client_connected: Callback function(client, addr) called when a client connects
            on_data_received: Callback function(client, data) called when data is received from a client
        """
        self.port = port
        self.on_client_connected = on_client_connected
        self.on_data_received = on_data_received
        self.server = None
        self.clients = []
        self._setup_server()
    
    def _setup_server(self):
        """Setup and bind the TCP server socket"""
        addr = socket.getaddrinfo('0.0.0.0', self.port)[0][-1]
        self.server = socket.socket()
        self.server.bind(addr)
        self.server.listen(5)  # Allow up to 5 queued connections
        self.server.setblocking(False)
    
    def accept_clients(self):
        """
        Accept new client connections.
        Should be called periodically in the main loop.
        """
        try:
            client, client_addr = self.server.accept()
            client.setblocking(False)
            self.clients.append(client)
            if self.on_client_connected:
                self.on_client_connected(client, client_addr)
        except:
            pass  # No new clients
    
    def broadcast(self, data):
        """
        Send data to all connected clients
        
        Args:
            data: bytes to send to all clients
        """
        disconnected_clients = []
        for client in self.clients:
            try:
                client.send(data)
            except:
                disconnected_clients.append(client)
        
        # Remove disconnected clients
        for client in disconnected_clients:
            self._remove_client(client)
    
    def send_to_client(self, client, data):
        """
        Send data to a specific client
        
        Args:
            client: The client socket to send to
            data: bytes to send
        """
        try:
            client.send(data)
        except:
            self._remove_client(client)
    
    def process_clients(self):
        """
        Process incoming data from all clients.
        Should be called periodically in the main loop.
        """
        for client in self.clients[:]:  # Copy of list to safely remove while iterating
            try:
                data = client.recv(1024)
                if data and self.on_data_received:
                    self.on_data_received(client, data)
            except:
                pass  # No data available or client disconnected
    
    def _remove_client(self, client):
        """
        Remove a client from the clients list
        
        Args:
            client: The client socket to remove
        """
        try:
            client.close()
        except:
            pass
        if client in self.clients:
            self.clients.remove(client)
    
    def get_client_count(self):
        """Get the number of connected clients"""
        return len(self.clients)
    
    def close(self):
        """Close the server and all client connections"""
        # Close all clients
        for client in self.clients[:]:
            self._remove_client(client)
        
        # Close server
        try:
            self.server.close()
        except:
            pass

