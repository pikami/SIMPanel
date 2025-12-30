"""
Bridge Module
Connects UART and TCP server together, routing messages between them using uasyncio.
"""

import uasyncio as asyncio
from ..hardware.uart_handler import UARTHandler
from ..network.tcp_server import TCPServer
from .uart_receiver import UARTReceiver


class Bridge:
    """Bridges UART and TCP server, routing messages between them using async operations"""

    def __init__(self, uart_config, tcp_port, logger=None):
        """
        Initialize the bridge

        Args:
            uart_config: Dict with UART configuration (uart_id, baudrate, tx_pin, rx_pin)
            tcp_port: TCP server port number
            logger: Optional logger instance for logging messages
        """
        self.logger = logger

        # List of UART receivers (objects implementing UARTReceiver interface)
        self.uart_receivers = []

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

        # Register TCP server as a UART receiver (it will broadcast to clients)
        self.register_uart_receiver(self.tcp)

    def register_uart_receiver(self, receiver):
        """
        Register a UART receiver that will process incoming UART messages.

        Args:
            receiver: Object implementing UARTReceiver interface (must have async process(data) method)
        """
        if receiver not in self.uart_receivers:
            self.uart_receivers.append(receiver)
            if self.logger:
                self.logger.printLn("Registered UART receiver:", type(receiver).__name__)

    def unregister_uart_receiver(self, receiver):
        """
        Unregister a UART receiver.

        Args:
            receiver: UART receiver to unregister
        """
        if receiver in self.uart_receivers:
            self.uart_receivers.remove(receiver)
            if self.logger:
                self.logger.printLn("Unregistered UART receiver:", type(receiver).__name__)

    async def _on_uart_data(self, data):
        """Async callback when data is received from UART"""
        if self.logger:
            self.logger.printLn("UART -> Receivers:", data)
        # Forward UART data to all registered receivers
        for receiver in self.uart_receivers:
            try:
                await receiver.process(data)
            except Exception as e:
                if self.logger:
                    self.logger.printLn(f"Error in receiver {type(receiver).__name__}:", e)
                else:
                    print(f"Error in receiver {type(receiver).__name__}: {e}")

    async def _on_tcp_data(self, reader, writer, data):
        """Async callback when data is received from TCP client"""
        if self.logger:
            self.logger.printLn("TCP -> UART:", data)
        # Forward TCP data to UART
        self.uart.write(data)

    async def _on_client_connected(self, reader, writer, addr):
        """Async callback when a TCP client connects"""
        if self.logger:
            self.logger.printLn("Client connected from", addr)

    async def run(self):
        """
        Run the bridge event loop.
        This starts the TCP server and UART processing loop.
        """
        # Start TCP server
        await self.tcp.start()

        # Start UART processing loop as a task
        uart_task = asyncio.create_task(self.uart.process_loop())

        try:
            # Keep the event loop running by waiting for the UART task
            # The TCP server runs in the background handling clients
            await uart_task
        except asyncio.CancelledError:
            pass
        finally:
            # Cleanup
            self.uart.stop()
            await self.tcp.close()

    async def close(self):
        """Close UART and TCP connections"""
        self.uart.close()
        await self.tcp.close()

