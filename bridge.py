"""
Bridge Module
Connects UART and TCP server together, routing messages between them.
"""

from uart_handler import UARTHandler
from tcp_server import TCPServer


class Bridge:
    """Bridges UART and TCP server, routing messages between them"""
    
    def __init__(self, uart_config, tcp_port, logger=None):
        """
        Initialize the bridge
        
        Args:
            uart_config: Dict with UART configuration (uart_id, baudrate, tx_pin, rx_pin)
            tcp_port: TCP server port number
            logger: Optional logger instance for logging messages
        """
        self.logger = logger
        
        # Initialize UART handler with callback
        self.uart = UARTHandler(
            uart_id=uart_config.get('uart_id', 0),
            baudrate=uart_config.get('baudrate', 115200),
            tx_pin=uart_config.get('tx_pin', 0),
            rx_pin=uart_config.get('rx_pin', 1),
            on_data_received=self._on_uart_data
        )
        
        # Initialize TCP server with callbacks
        self.tcp = TCPServer(
            port=tcp_port,
            on_client_connected=self._on_client_connected,
            on_data_received=self._on_tcp_data
        )
    
    def _on_uart_data(self, data):
        """Callback when data is received from UART"""
        if self.logger:
            self.logger.printLn("UART -> TCP:", data)
        # Forward UART data to all TCP clients
        self.tcp.broadcast(data)
    
    def _on_tcp_data(self, client, data):
        """Callback when data is received from TCP client"""
        if self.logger:
            self.logger.printLn("TCP -> UART:", data)
        # Forward TCP data to UART
        self.uart.write(data)
    
    def _on_client_connected(self, client, addr):
        """Callback when a TCP client connects"""
        if self.logger:
            self.logger.printLn("Client connected from", addr)
    
    def process(self):
        """
        Process both UART and TCP operations.
        Should be called periodically in the main loop.
        """
        # Accept new TCP clients
        self.tcp.accept_clients()
        
        # Process incoming UART data
        self.uart.process()
        
        # Process incoming TCP data
        self.tcp.process_clients()
    
    def close(self):
        """Close UART and TCP connections"""
        self.uart.close()
        self.tcp.close()

